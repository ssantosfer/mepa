"""
Este módulo implementa o REPL (Read–Eval–Print Loop) do interpretador MEPA.

Ele fornece a interface textual onde o usuário pode:
- Carregar programas MEPA (`LOAD`)
- Listar código-fonte (`LIST`)
- Inserir/remover linhas (`INS`, `DEL`)
- Executar o programa (`RUN`)
- Depurar passo a passo (`DEBUG`)
- Salvar alterações (`SAVE`)
- Encerrar (`EXIT`)

O REPL é responsável somente por I/O e controle.
A execução do código MEPA é responsabilidade do `MepaInterpreter`.
A depuração passo-a-passo é responsabilidade do `Debugger`.
"""

from mepa_program import MepaProgram
from mepa_interpreter import MepaInterpreter
from mepa_debugger import Debugger
from utils import prompt_confirm


def run_repl():
    """
    Inicia o loop principal do REPL.
    Mantém um MepaProgram carregado e cria interpretadores conforme necessário.
    """
    prog = MepaProgram()
    interp = None  # Interpretador será recriado a cada RUN/DEBUG

    # Comando LOAD — lê arquivo MEPA do disco
    def do_load(args: str):
        nonlocal prog, interp

        if not args:
            print("LOAD requer o caminho do arquivo.")
            return

        path = args.strip()

        # Caso existam modificações não salvas
        if prog.modified:
            save = prompt_confirm(
                f"Arquivo atual ('{prog.filename or 'memória'}') contém alterações não salvas. Deseja salvar")
            if save:
                try:
                    prog.save_to_file()
                    print(f"Arquivo '{prog.filename}' salvo com sucesso.")
                except Exception as e:
                    print(f"Erro ao salvar arquivo: {e}")
                    return

        # Tenta carregar o arquivo
        try:
            prog.load_from_file(path)
            interp = MepaInterpreter(prog)
            print(f"Arquivo '{path}' carregado com sucesso.")
        except Exception as e:
            print(f"Erro ao carregar o arquivo: {e}")

    # Comando LIST — mostra o código-fonte na memória (paginado)
    def do_list(args: str):
        pages = prog.list_source()
        if not pages:
            print("Nenhum código na memória.")
            return

        for i, pg in enumerate(pages, start=1):
            for line in pg:
                print(line)
            if i < len(pages):
                input("Pressione Enter para continuar.")

    # Comando INS — insere ou substitui linha MEPA
    def do_ins(args: str):
        nonlocal prog

        if not args:
            print("INS requer: INS <LINHA> <INSTRUÇÃO>")
            return

        parts = args.strip().split(None, 1)

        # Valida número da linha
        try:
            lineno = int(parts[0])
            if lineno < 0:
                print("Linha não pode ser negativa.")
                return
        except Exception:
            print("Número de linha inválido.")
            return

        instr_text = parts[1] if len(parts) > 1 else ""

        existed = prog.insert_line(lineno, instr_text)

        if existed:
            print("Linha substituída:")
        else:
            print("Linha inserida:")

        label, text = prog.lines[lineno]
        print(f"{lineno} {label + ': ' if label else ''}{text}")

    # Comando DEL — remove linha ou intervalo de linhas
    def do_del(args: str):
        nonlocal prog

        if not args:
            print("DEL requer intervalo: DEL <LINHA> ou DEL <LINHA_I> <LINHA_F>")
            return

        tokens = args.strip().split()

        try:
            # Apagar apenas 1 linha
            if len(tokens) == 1:
                ln = int(tokens[0])
                removed = prog.delete_line(ln)

                if removed:
                    label, instr = removed
                    print("Linha removida:")
                    print(f"{ln} {label + ': ' if label else ''}{instr}")
                else:
                    print("Erro: Linha inexistente")

            # Apagar intervalo
            elif len(tokens) == 2:
                li = int(tokens[0])
                lf = int(tokens[1])

                removed = prog.delete_range(li, lf)

                if not removed:
                    print("Nenhuma linha removida no intervalo informado.")
                else:
                    print("Linhas removidas:")
                    for ln, (label, instr) in removed:
                        print(f"{ln} {label + ': ' if label else ''}{instr}")

            else:
                print("DEL: sintaxe inválida.")

        except ValueError as ve:
            print(f"Erro: {ve}")

    # Comando SAVE — salva programa no arquivo
    def do_save(args: str):
        target = args.strip() if args and args.strip() else None

        try:
            if target:
                prog.save_to_file(target)
                print(f"Arquivo '{target}' salvo com sucesso.")
            else:
                prog.save_to_file()
                print(f"Arquivo '{prog.filename}' salvo com sucesso.")
        except Exception as e:
            print(f"Erro ao salvar o arquivo: {e}")

    # Comando RUN — executa o programa MEPA inteiro
    def do_run(args: str):
        nonlocal interp, prog

        if not prog.lines:
            print("Nenhum código na memória.")
            return

        try:
            interp = MepaInterpreter(prog)
            interp.run()
        except Exception as e:
            print(e)

    def do_debug(args: str):
        nonlocal interp, prog

        if not prog.lines:
            print("Nenhum código na memória.")
            return

        interp = MepaInterpreter(prog)
        dbg = Debugger(interp)

        dbg.start()
        in_debug = True

        while in_debug:
            cmd = input("> ").strip()
            if not cmd:
                continue

            parts = cmd.split(None, 1)
            cmdu = parts[0].upper()

            # Permitir comandos do REPL dentro do debug
            if cmdu in ('LOAD', 'RUN', 'INS', 'DEL', 'EXIT', 'SAVE'):
                return cmd

            # Step
            if cmdu == 'NEXT':
                res = dbg.step()
                if res is None:
                    in_debug = False
                    break

            # Mostrar pilha
            elif cmdu == 'STACK':
                dbg.stack()

            # Sair do debug
            elif cmdu == 'STOP':
                print("Modo de depuração finalizado!")
                in_debug = False
                break

            else:
                print(
                    "Comando inválido. Use NEXT, STACK, STOP ou comandos do REPL (LOAD,RUN,INS,DEL,SAVE,EXIT).")

    while True:
        try:
            raw = input("> ").rstrip()
        except EOFError:
            print("EOF recebido. Encerrando.")
            break

        if not raw:
            continue

        parts = raw.strip().split(None, 1)
        cmd = parts[0].upper()
        args = parts[1] if len(parts) > 1 else ""

        # Mapeamento de comandos
        if cmd == 'LOAD':
            do_load(args)

        elif cmd == 'LIST':
            do_list(args)

        elif cmd == 'INS':
            do_ins(args)

        elif cmd == 'DEL':
            do_del(args)

        elif cmd == 'SAVE':
            do_save(args)

        elif cmd == 'RUN':
            do_run(args)

        elif cmd == 'DEBUG':
            ret = do_debug(args)

            # Caso user execute LOAD/SAVE durante debug
            if isinstance(ret, str):
                forwarded = ret.strip()
                if forwarded:
                    fparts = forwarded.split(None, 1)
                    fcmd = fparts[0].upper()
                    fargs = fparts[1] if len(fparts) > 1 else ""

                    if fcmd == 'LOAD':
                        do_load(fargs)
                    elif fcmd == 'RUN':
                        do_run(fargs)
                    elif fcmd == 'INS':
                        do_ins(fargs)
                    elif fcmd == 'DEL':
                        do_del(fargs)
                    elif fcmd == 'SAVE':
                        do_save(fargs)

        elif cmd == 'EXIT':
            # Avisar sobre alterações não salvas
            if prog.modified:
                save = prompt_confirm(
                    f"Arquivo atual ('{prog.filename or 'memória'}') contém alterações não salvas. Deseja salvar")
                if save:
                    try:
                        prog.save_to_file()
                        print(f"Arquivo '{prog.filename}' salvo com sucesso.")
                    except Exception as e:
                        print(f"Erro ao salvar arquivo: {e}")
                        continue
            print("Fim da execução.")
            break

        else:
            print("Erro: comando inválido")