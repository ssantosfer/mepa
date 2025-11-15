from typing import Optional


def int_or_error(s: str, msg: str) -> int:
    try:
        return int(s)
    except Exception:
        raise RuntimeError(msg)


def prompt_confirm(msg: str) -> bool:
    """Pede confirmação S/N ao usuário. Retorna True para 'S' e False para 'N'."""
    while True:
        r = input(f"{msg} (S/N)? ").strip().upper()
        if r in ("S", "N"):
            return r == "S"


def strip_comment(text: str) -> str:
    """Remove comentário iniciando com '#' e retira espaços finais."""
    if '#' in text:
        return text.split('#', 1)[0].rstrip()
    return text