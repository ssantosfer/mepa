"""
Este módulo implementa o interpretador da linguagem MEPA, oferecendo:

- Pilha de execução
- Memória de variáveis
- Execução sequencial de instruções
- Resolução de labels e saltos
- Debugger passo a passo
- Tratamento de erros de execução
- Rotinas aritméticas, lógicas e de comparação
- Instruções de controle de fluxo (DSVS, DSVF)
- Impressão de valores (IMPR)

A classe principal é `MepaInterpreter`, que recebe um objeto `MepaProgram`
e executa suas instruções conforme a semântica da máquina MEPA.
"""

import sys
from typing import List, Dict, Optional
from utils import int_or_error
from mepa_program import MepaProgram
import shlex


class Stack:
    """
    Implementa a pilha de execução da máquina MEPA.

    A pilha armazena apenas inteiros. Todas as operações MEPA que manipulam
    valores usam esta pilha.

    Métodos principais:
        push(v): empilha valor
        pop(): remove o topo da pilha
        pop2(): remove os dois valores do topo (para operações binárias)
        peek(): consulta o topo sem remover
    """

    def __init__(self) -> None:
        """Inicializa a pilha vazia."""
        self.data: List[int] = []

    def push(self, v: int) -> None:
        """Empilha um valor inteiro."""
        self.data.append(v)

    def pop(self) -> int:
        """
        Remove e retorna o valor do topo da pilha.

        Raises:
            RuntimeError: Se a pilha estiver vazia.
        """
        if not self.data:
            raise RuntimeError("Pilha vazia.")
        return self.data.pop()

    def pop2(self):
        """
        Remove e retorna os dois valores do topo.

        Returns:
            tuple: (a, b) onde 'a' é o penúltimo e 'b' é o último.

        Raises:
            RuntimeError: Se houver menos de 2 elementos na pilha.
        """
        if len(self.data) < 2:
            raise RuntimeError("Pilha com elementos insuficientes.")
        b = self.data.pop()
        a = self.data.pop()
        return a, b

    def peek(self):
        """Retorna o topo da pilha sem remover, ou None se vazia."""
        if not self.data:
            return None
        return self.data[-1]

    def __len__(self):
        """Retorna o número de elementos na pilha."""
        return len(self.data)

class Memory:
    """
    Implementa a memória de variáveis da máquina MEPA.

    Cada posição de memória armazena um inteiro.
    A memória é explicitamente alocada via AMEM.
    """

    def __init__(self) -> None:
        """Inicializa memória vazia."""
        self.data: List[int] = []

    def allocate(self, n: int) -> None:
        """Aloca `n` células zeradas."""
        self.data = [0] * n

    def clear(self) -> None:
        """Limpa toda memória (usada com DMEM)."""
        self.data = []

    def load(self, addr: int) -> int:
        """
        Lê valor de um endereço da memória.

        Args:
            addr (int): índice da memória.

        Raises:
            RuntimeError: Se o endereço for inválido.
        """
        if addr < 0 or addr >= len(self.data):
            raise RuntimeError(f"Endereço de memória inválido {addr}.")
        return self.data[addr]

    def store(self, addr: int, v: int) -> None:
        """
        Escreve um valor em uma posição da memória.

        Args:
            addr (int): posição.
            v (int): valor.

        Raises:
            RuntimeError: Se o endereço for inválido.
        """
        if addr < 0 or addr >= len(self.data):
            raise RuntimeError(f"Endereço de memória inválido {addr}.")
        self.data[addr] = v

class MepaInterpreter:
    """
    Interpretador da linguagem MEPA.

    Ele recebe um `MepaProgram`, e fornece:
        - Execução direta (run)
        - Execução passo a passo (execute_next)
        - Debugger controlado pelo usuário
        - Manipulação da pilha e memória
        - Instruções aritméticas, lógicas e de fluxo de controle

    Atributos principais:
        prog: MepaProgram
            Programa sendo interpretado.

        stack: Stack
            Pilha de execução.

        memory: Memory
            Memória de variáveis.

        ip_list: List[int]
            Lista de números de linha ordenados.

        ip_index_map: Dict[int, int]
            Mapa: numero_da_linha → índice na ip_list.

        pc: Optional[int]
            Program Counter, indexado em ip_list.

        terminated: bool
            Indica se o programa terminou.

        ops: dict
            Tabela de despacho de instruções MEPA → métodos Python.
    """

    def __init__(self, program: MepaProgram, output_stream=None) -> None:
        """
        Cria o interpretador associando-o a um programa MEPA.

        Args:
            program (MepaProgram): Programa carregado.
            output_stream: Onde IMPR escreve (stdout por padrão).
        """
        self.prog = program
        self.stack = Stack()
        self.memory = Memory()

        # Lista ordenada de números de linha
        self.ip_list: List[int] = []

        # Mapeamento line_number → índice em ip_list
        self.ip_index_map: Dict[int, int] = {}

        # Program Counter (PC)
        self.pc: Optional[int] = None

        # Flag de término da execução
        self.terminated = False

        # Onde escrever a saída de IMPR
        self.output_stream = output_stream or sys.stdout

        # Tabela de despacho das instruções MEPA
        self.ops = {
            'INPP': self.op_inpp,
            'AMEM': self.op_amem,
            'DMEM': self.op_dmem,
            'PARA': self.op_para,
            'CRCT': self.op_crct,
            'CRVL': self.op_crvl,
            'ARMZ': self.op_armz,
            'SOMA': self.op_soma,
            'SUBT': self.op_subt,
            'MULT': self.op_mult,
            'DIVI': self.op_divi,
            'INVR': self.op_invr,
            'CONJ': self.op_conj,
            'DISJ': self.op_disj,

            # Comparações
            'CMME': lambda t: self.op_cmp(t, lambda a, b: 1 if a < b else 0),
            'CMMA': lambda t: self.op_cmp(t, lambda a, b: 1 if a > b else 0),
            'CMIG': lambda t: self.op_cmp(t, lambda a, b: 1 if a == b else 0),
            'CMDG': lambda t: self.op_cmp(t, lambda a, b: 1 if a != b else 0),
            'CMEG': lambda t: self.op_cmp(t, lambda a, b: 1 if a <= b else 0),
            'CMAG': lambda t: self.op_cmp(t, lambda a, b: 1 if a >= b else 0),

            # Saltos
            'DSVS': self.op_dsvs,
            'DSVF': self.op_dsvf,

            # No-op
            'NADA': lambda t: None,

            # Impressão
            'IMPR': self.op_impr,
        }

    def prepare(self) -> None:
        """
        Prepara o interpretador para executar:

        - Ordena as linhas do programa
        - Reconstrói o mapa de índices
        - Zera pilha e memória
        - Define o PC para a primeira linha
        """
        items = sorted(self.prog.lines.items(), key=lambda x: x[0])
        self.ip_list = [ln for ln, _ in items]
        self.ip_index_map = {ln: i for i, (ln, _) in enumerate(items)}

        # PC começa na primeira linha
        self.pc = 0 if self.ip_list else None

        # Reset dos estados de execução
        self.stack = Stack()
        self.memory = Memory()
        self.terminated = False

    def current_line_and_instr(self):
        """Retorna (numero_da_linha, instrucao_textual) da linha atual."""
        if self.pc is None:
            return None, None
        ln = self.ip_list[self.pc]
        instr = self.prog.lines[ln][1]
        return ln, instr

    def run(self) -> None:
        """
        Executa o programa MEPA até terminar normalmente ou por erro.

        Raises:
            RuntimeError: Se ocorrer erro na execução.
        """
        if not self.prog.lines:
            raise RuntimeError("Nenhum código carregado na memória.")

        self.prepare()

        while self.pc is not None and not self.terminated:
            ln = self.ip_list[self.pc]
            instr_line = self.prog.lines[ln][1]

            try:
                self.execute_instruction(instr_line, ln)
            except Exception as e:
                raise RuntimeError(f"Erro ao executar linha {ln}: {e}")

            # Avança PC (exceto se saltou)
            if not self.terminated and self.pc is not None:
                self.pc += 1
                if self.pc >= len(self.ip_list):
                    self.pc = None

    def execute_next(self):
        """
        Executa a próxima instrução do interpretador.

        Retorna:
            True sempre, para sinalizar que a instrução foi executada.

        Raises:
            RuntimeError: Se a execução já acabou.
        """
        if self.pc is None:
            raise RuntimeError("Nada a executar.")

        ln = self.ip_list[self.pc]
        instr_line = self.prog.lines[ln][1]

        self.execute_instruction(instr_line, ln)

        # Avança PC caso não tenha havido salto
        if not self.terminated and self.pc is not None:
            self.pc += 1
            if self.pc >= len(self.ip_list):
                self.pc = None

        return True

    def execute_instruction(self, instr_line: Optional[str], lineno: int) -> None:
        """
        Interpreta e executa uma instrução textual.

        Args:
            instr_line (str): A instrução MEPA.
            lineno (int): Número da linha apenas para relatórios de erro.
        """
        if instr_line is None:
            return

        # Divide tokens mantendo compatibilidade com strings
        toks = shlex.split(instr_line)
        if not toks:
            return

        op = toks[0].upper()
        handler = self.ops.get(op)

        if handler is None:
            raise RuntimeError(f"Instrução desconhecida: {op}")

        handler(toks)

    #INSTRUÇÕES MEPA
    def op_inpp(self, toks):
        """INPP — Inicializa a pilha."""
        self.stack = Stack()

    def op_amem(self, toks):
        """AMEM n — aloca n posições de memória iniciadas com zero."""
        if len(toks) < 2:
            raise RuntimeError("AMEM requer um argumento.")
        m = int_or_error(toks[1], f"AMEM: argumento inválido '{toks[1]}'")
        self.memory.data = [0] * m

    def op_dmem(self, toks):
        """DMEM — limpa totalmente a memória."""
        self.memory.clear()

    def op_para(self, toks):
        """PARA — encerra a execução imediatamente."""
        self.terminated = True
        self.pc = None

    def op_crct(self, toks):
        """CRCT k — empilha a constante k."""
        if len(toks) < 2:
            raise RuntimeError("CRCT requer uma constante.")
        k = int_or_error(toks[1], f"CRCT: argumento inválido '{toks[1]}'")
        self.stack.push(k)

    def op_crvl(self, toks):
        """CRVL n — carrega da memória[n] e empilha."""
        if len(toks) < 2:
            raise RuntimeError("CRVL requer um endereço.")
        n = int_or_error(toks[1], f"CRVL: argumento inválido '{toks[1]}'")
        v = self.memory.load(n)
        self.stack.push(v)

    def op_armz(self, toks):
        """ARMZ n — armazena o topo da pilha em memória[n]."""
        if len(toks) < 2:
            raise RuntimeError("ARMZ requer um endereço.")
        n = int_or_error(toks[1], f"ARMZ: argumento inválido '{toks[1]}'")
        v = self.stack.pop()
        self.memory.store(n, v)

    def op_soma(self, toks):
        """SOMA — desempilha 2 valores e empilha (a + b)."""
        a, b = self.stack.pop2()
        self.stack.push(a + b)

    def op_subt(self, toks):
        """SUBT — desempilha 2 valores e empilha (a - b)."""
        a, b = self.stack.pop2()
        self.stack.push(a - b)

    def op_mult(self, toks):
        """MULT — desempilha 2 valores e empilha (a * b)."""
        a, b = self.stack.pop2()
        self.stack.push(a * b)

    def op_divi(self, toks):
        """DIVI — divisão inteira, erro se divisor == 0."""
        a, b = self.stack.pop2()
        if b == 0:
            raise RuntimeError("Divisão por zero.")
        self.stack.push(a // b)

    def op_invr(self, toks):
        """INVR — inverte o sinal do topo da pilha."""
        v = self.stack.pop()
        self.stack.push(-v)


    def op_conj(self, toks):
        """CONJ — operação lógica AND (tratando valores != 0 como verdadeiro)."""
        a, b = self.stack.pop2()
        self.stack.push(1 if (a != 0 and b != 0) else 0)

    def op_disj(self, toks):
        """DISJ — operação lógica OR."""
        a, b = self.stack.pop2()
        self.stack.push(1 if (a != 0 or b != 0) else 0)

    def op_cmp(self, toks, cmp_fn):
        """Função genérica utilizada pelas instruções de comparação."""
        a, b = self.stack.pop2()
        self.stack.push(cmp_fn(a, b))


    def _resolve_and_jump(self, token: str) -> None:
        """
        Resolve labels ou números e ajusta o PC para o destino.

        Args:
            token (str): Ex: "40", "LOOP", "FIM".
        """
        target_line = token
        line_no = self.prog.resolve_target(target_line)

        if line_no not in self.ip_index_map:
            raise RuntimeError(f"Destino inválido: {token}")

        # Ajusta PC para um índice da ip_list
        self.pc = self.ip_index_map[line_no]

    def op_dsvs(self, toks):
        """DSVS label — desvio incondicional."""
        if len(toks) < 2:
            raise RuntimeError("DSVS requer um destino.")
        self._resolve_and_jump(toks[1])

    def op_dsvf(self, toks):
        """
        DSVF label — desvio condicional (salta se topo == 0).
        """
        if len(toks) < 2:
            raise RuntimeError("DSVF requer um destino.")

        v = self.stack.pop()
        if v == 0:
            self._resolve_and_jump(toks[1])

    def op_impr(self, toks):
        """IMPR — imprime o topo da pilha."""
        top = self.stack.peek()
        if top is None:
            raise RuntimeError("IMPR: pilha vazia.")
        print(top, file=self.output_stream)