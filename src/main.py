from __future__ import annotations

import os
import sys
from pathlib import Path


def iniciar() -> None:
    arquivo = Path(__file__).resolve()
    try:
        from streamlit import runtime
    except ModuleNotFoundError:
        venv_python = arquivo.parent.parent / ".venv" / "bin" / "python"
        if sys.prefix == sys.base_prefix and venv_python.exists():
            os.execv(str(venv_python), [str(venv_python), "-m", "streamlit", "run", str(arquivo), *sys.argv[1:]])
        raise

    if runtime.exists():
        from view.app import executar_app

        executar_app()
    else:
        from streamlit.web import cli as stcli

        sys.argv = ["streamlit", "run", str(arquivo), *sys.argv[1:]]
        sys.exit(stcli.main())


iniciar()
