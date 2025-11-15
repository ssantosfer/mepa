"""
Este módulo implementa o depurador (debugger) utilizado para
execução passo a passo de programas MEPA.
Ele fornece comandos como NEXT e STACK, reproduzindo o estilo
tradicional de depuração do interpretador original.
"""

from typing import Optional
from mepa_interpreter import MepaInterpreter


class Debugger:
    """
    Classe responsável por controlar a execução passo a passo
    do interpretador MEPA, permitindo inspeção do estado interno
    (memória e pilha) e avanço instrução a instrução.

    A lógica aqui replica um fluxo clássico de depuração:
    - NEXT mostra a instrução atual, depois executa, depois mostra a próxima.
    - STACK executa silenciosamente uma instrução e imprime o estado interno.
    """

    def __init__(self, interp: MepaInterpreter) -> None:
        # Interpretador MEPA, responsável pela execução das instruções
        self.interp = interp

        # Flag que indica se o depurador está ativo ou não
        self.running = False

        # Guarda a linha numérica que já foi exibida ao usuário
        # no último NEXT. Assim, podemos decidir quando exibir a instrução novamente.
        self.last_shown_ln: Optional[int] = None

    def start(self) -> None:
        """
        Inicializa o depurador e exibe a primeira instrução do programa,
        sem executá‑la. Isso permite que o usuário tenha contexto antes
        de avançar passo a passo.
        """
        self.interp.prepare()  # Reseta e prepara o interpretador
        self.running = True
        print("Iniciando modo de depuração:")

        ln, instr = self.interp.current_line_and_instr()
        if ln is not None:
            print(f"{ln} {instr}")
            self.last_shown_ln = ln
        else:
            self.last_shown_ln = None

    def step(self) -> bool:
        """
        Avança uma instrução no estilo NEXT.

        Regra geral:
        - Se a instrução atual **ainda não foi exibida**, NEXT apenas exibe.
        - Se **já foi exibida**, NEXT executa e então mostra a próxima.

        Retorna True se o depurador continua ativo.
        Retorna False se o programa acabou ou houve erro crítico.
        """

        if not self.running:
            print("Não está em modo de depuração.")
            return False

        ln, instr = self.interp.current_line_and_instr()

        # Caso o programa já tenha terminado
        if ln is None:
            print("Fim da execução.")
            self.last_shown_ln = None
            return False

        # Caso A: instrução atual ainda NÃO exibida → apenas exibir
        if ln != self.last_shown_ln:
            print(f"{ln} {instr}")
            self.last_shown_ln = ln
            return True  # Nada foi executado ainda

        # Caso B: instrução já exibida → executar e mostrar a próxima
        try:
            self.interp.execute_next()
        except Exception as e:
            print(f"Erro ao executar instrução: {e}")
            return False

        ln_next, instr_next = self.interp.current_line_and_instr()

        # Caso tenha terminado após a execução
        if ln_next is None:
            print("Fim da execução.")
            self.last_shown_ln = None
            return False

        print(f"{ln_next} {instr_next}")
        self.last_shown_ln = ln_next
        return True

    def stack(self) -> None:
        """
        Exibe o estado interno (memória + pilha) após executar
        silenciosamente a próxima instrução.

        - Executa a próxima instrução sem imprimir nada.
        - Mostra a memória e a pilha num formato contínuo.
        - Reseta last_shown_ln para garantir que o próximo NEXT
          exibirá a nova linha antes de executá‑la.
        """

        if not self.running:
            print("Não está em modo de depuração.")
            return

        ln_before, _ = self.interp.current_line_and_instr()

        # Executa silenciosamente a próxima instrução
        if ln_before is not None:
            try:
                self.interp.execute_next()
            except Exception as e:
                print(f"Erro ao executar instrução antes do STACK: {e}")

        # Garante que o próximo NEXT mostrará a instrução atual
        self.last_shown_ln = None

        # Impressão da memória + pilha
        print("Conteúdo da pilha")

        mem = self.interp.memory.data
        stk = self.interp.stack.data

        if not mem and not stk:
            print("(vazia)")
            return

        # Primeiro memória
        for i, v in enumerate(mem):
            print(f"{i}: {v}")

        # Após a memória, imprime a pilha como sequência
        base = len(mem)
        for j, v in enumerate(stk):
            print(f"{base + j}: {v}")

    def print_stack_and_mem(self) -> None:
        """
        Imprime memória e pilha, sem execução implícita.
        """
        mem = self.interp.memory.data
        stk = self.interp.stack.data

        print("Conteúdo da pilha")
        if not mem and not stk:
            print("(vazia)")
            return

        for i, v in enumerate(mem):
            print(f"{i}: {v}")

        base = len(mem)
        for j, v in enumerate(stk):
            print(f"{base + j}: {v}")
