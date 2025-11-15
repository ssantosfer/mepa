"""
Este módulo define a classe `MepaProgram`, responsável por armazenar,
carregar, salvar, manipular e indexar programas MEPA com linhas numeradas,
rótulos e instruções.

Ele NÃO executa código — apenas gerencia a estrutura textual do programa.
A execução é feita no módulo `mepa_interpreter.py`.

Funcionalidades principais:
- Ler arquivos MEPA formatados em "<linha> <instrucao>"
- Interpretar rótulos (ex: LOOP:)
- Associar rótulos a números de linha
- Inserir, remover e listar linhas
- Resolver destinos de saltos (labels ou números)
"""

from typing import Dict, Tuple, Optional
from utils import strip_comment


class MepaProgram:
    def __init__(self) -> None:
        """Inicializa o programa vazio, sem linhas e sem arquivo associado."""
        # Mapa principal de linhas do programa
        self.lines: Dict[int, Tuple[Optional[str], str]] = {}

        # Caminho do arquivo associado (quando salvo ou carregado)
        self.filename: Optional[str] = None

        # Flag que indica se houve modificações desde o último salvamento
        self.modified: bool = False

        # Tabela de labels para acesso rápido ao resolver saltos
        self.label_map: Dict[str, int] = {}

    def clear(self) -> None:
        """
        Remove todas as linhas e reseta o estado interno do programa.

        Usado, por exemplo, ao carregar um novo arquivo.
        """
        self.lines.clear()
        self.filename = None
        self.modified = False
        self.label_map.clear()

    def load_from_file(self, path: str) -> None:
        """
        Carrega um arquivo MEPA para a estrutura interna.

        O formato esperado é:
            <numero_da_linha> [label:] <instrução>   ; comentário opcional

        Args:
            path (str): Caminho do arquivo MEPA.

        Raises:
            IOError: Se o arquivo não puder ser aberto.
            ValueError: Se alguma linha estiver em formato inválido.
        """
        try:
            with open(path, 'r', encoding='utf-8') as f:
                raw = f.readlines()
        except Exception as e:
            raise IOError(f"Erro ao carregar o arquivo: {e}")

        self.lines.clear()

        for l in raw:
            line = l.rstrip('\n').rstrip('\r')
            if not line.strip():
                continue  # linha vazia

            # Separa <numero> do resto
            try:
                parts = line.strip().split(None, 1)
                lineno = int(parts[0])
                rest = parts[1] if len(parts) > 1 else ""
            except Exception:
                raise ValueError(f"Linha de arquivo inválida: {line}")

            # Remove comentários
            rest = strip_comment(rest).strip()

            # Sem instrução válida → vira linha vazia
            if not rest:
                instr_text = ""
                label = None

            else:
                # Detecta rótulos (LABEL:)
                label = None
                instr_text = rest

                toks = rest.split(None, 1)
                if toks[0].endswith(':'):
                    label = toks[0][:-1]
                    instr_text = toks[1] if len(toks) > 1 else ""
                    instr_text = instr_text.strip()

            # Armazena
            self.lines[lineno] = (label, instr_text)

        self.filename = path
        self.modified = False
        self._rebuild_label_index()

    def save_to_file(self, path: Optional[str] = None) -> None:
        """
        Salva o programa atual em um arquivo MEPA.

        Args:
            path (Optional[str]):
                Caminho do arquivo. Se None, usa o arquivo previamente aberto.

        Raises:
            IOError: Se não houver arquivo associado e nenhum caminho for dado.
        """
        if path is None:
            if self.filename is None:
                raise IOError("Nenhum arquivo associado. Use SAVE <arquivo> para salvar pela primeira vez.")
            path = self.filename

        with open(path, 'w', encoding='utf-8') as f:
            for lineno in sorted(self.lines.keys()):
                label, instr = self.lines[lineno]

                if label:
                    # Caso linha contenha LABEL: <instr>
                    if instr:
                        f.write(f"{lineno} {label}: {instr}\n")
                    else:
                        f.write(f"{lineno} {label}:\n")
                else:
                    # Apenas instrução
                    if instr:
                        f.write(f"{lineno} {instr}\n")
                    else:
                        f.write(f"{lineno}\n")

        self.filename = path
        self.modified = False
        self._rebuild_label_index()

    def list_source(self, page_size: int = 20):
        """
        Retorna o código do programa paginado para exibição no console.

        Args:
            page_size (int): Quantidade de linhas por página.

        Returns:
            list[list[str]]: Lista de páginas, cada uma contendo strings de linhas.
        """
        items = sorted(self.lines.items())
        pages = []
        page = []

        for (ln, (label, instr)) in items:
            # Monta a linha formatada
            if label:
                if instr:
                    page.append(f"{ln} {label}: {instr}")
                else:
                    page.append(f"{ln} {label}:")
            else:
                if instr:
                    page.append(f"{ln} {instr}")
                else:
                    page.append(f"{ln}")

            # Gerencia quebra de página
            if len(page) >= page_size:
                pages.append(page)
                page = []

        if page:
            pages.append(page)

        return pages

    def insert_line(self, lineno: int, text: str) -> bool:
        """
        Insere ou substitui uma linha no programa.

        Args:
            lineno (int): Número da linha a inserir.
            text (str): Texto da linha (label opcional e instrução).

        Returns:
            bool: True se substituiu uma linha existente, False se era nova.
        """
        text = strip_comment(text).strip()
        label = None
        instr_text = text

        # Verifica se há LABEL: na inserção
        if instr_text:
            toks = instr_text.split(None, 1)
            if toks[0].endswith(':'):
                label = toks[0][:-1]
                instr_text = toks[1] if len(toks) > 1 else ""

        existed = lineno in self.lines
        self.lines[lineno] = (label, instr_text.strip())

        self.modified = True
        self._rebuild_label_index()

        return existed

    def delete_line(self, lineno: int):
        """
        Remove uma única linha do programa.

        Args:
            lineno (int): Número da linha a remover.

        Returns:
            tuple | None: A linha removida ou None se ela não existia.
        """
        return self.lines.pop(lineno, None)

    def delete_range(self, lstart: int, lend: int):
        """
        Remove um intervalo de linhas.

        Args:
            lstart (int): Linha inicial.
            lend (int): Linha final.

        Raises:
            ValueError: Se lstart > lend.

        Returns:
            list: Lista das linhas removidas.
        """
        if lstart > lend:
            raise ValueError("Intervalo inválido: início maior que fim.")

        removed = []
        for ln in sorted(list(self.lines.keys())):
            if lstart <= ln <= lend:
                removed.append((ln, self.lines.pop(ln)))

        if removed:
            self.modified = True
            self._rebuild_label_index()

        return removed

    def _rebuild_label_index(self) -> None:
        """
        Reconstrói o índice de labels para busca rápida.

        Chamada sempre que linhas são alteradas.
        """
        self.label_map.clear()

        for ln, (label, _) in self.lines.items():
            if label:
                # Armazena labels sempre em upper-case
                self.label_map[label.upper()] = ln

    def resolve_target(self, token: str) -> int:
        """
        Resolve um destino de salto, que pode ser número ou label.

        Args:
            token (str): Ex: "40", "LOOP", "END".

        Returns:
            int: Número da linha correspondente.

        Raises:
            ValueError: Para labels inexistentes ou tokens inválidos.
        """
        token = token.strip()

        # Tenta converter para inteiro
        try:
            return int(token)
        except Exception:
            pass

        # Tenta como label
        upper = token.upper()
        if upper in self.label_map:
            return self.label_map[upper]

        raise ValueError(f"Identificador '{token}' inválido")

    def get_sorted_lines(self):
        """
        Retorna as linhas ordenadas apenas com número e instrução.

        Returns:
            list[tuple[int, str]]:
                Uma lista como [(10, "CRCT 1"), (20, "SOMA"), ...]
        """
        return [(ln, self.lines[ln][1]) for ln in sorted(self.lines.keys())]

    def get_instruction_at_line(self, line: int):
        """
        Retorna a instrução textual presente na linha dada.

        Args:
            line (int): Número da linha.

        Returns:
            Optional[str]: Instrução ou None se a linha não existir.
        """
        if line in self.lines:
            return self.lines[line][1]
        return None
