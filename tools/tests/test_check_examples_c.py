import shutil
from pathlib import Path

import check_examples_c
import pytest

FENCE = "```"
COMPILER = shutil.which("gcc") or shutil.which("cc")
needs_compiler = pytest.mark.skipif(COMPILER is None, reason="no hay compilador de C")


def write_chapter(tmp_path: Path, *blocks: str) -> str:
    chapter = tmp_path / "01-test.md"
    body = "\n".join(f"{FENCE}c\n{block}\n{FENCE}\n" for block in blocks)
    chapter.write_text(f"# T\n\n{body}", encoding="utf-8")
    return str(chapter)


def run_main(tmp_path: Path, capsys: pytest.CaptureFixture[str], *blocks: str) -> tuple[int, str]:
    assert COMPILER is not None
    code = check_examples_c.main([COMPILER, write_chapter(tmp_path, *blocks)])
    return code, capsys.readouterr().out


HELLO = '#include <stdio.h>\nint main(void) {\n    printf("%d\\n", 6 * 7);  // => 42\n}'


def test_parse_block_reads_leading_directives_only() -> None:
    block = check_examples_c.parse_block(
        2, "// cc: -O2 -DN=3\n// con: util.c\n// código-salida: 3\nint main(void) { return 3; }"
    )
    assert (block.flags, block.extra, block.exit_code, block.compile_only) == (
        ["-O2", "-DN=3"],
        ["util.c"],
        3,
        False,
    )
    assert check_examples_c.parse_block(0, "int x;\n// solo-compilar").compile_only is False
    assert check_examples_c.parse_block(0, "// archivo: lib/u.h\nint f(void);").file == "lib/u.h"
    assert check_examples_c.parse_block(0, "// solo-compilar\nint x;").compile_only is True
    # Un comentario que empieza como una directiva, sin ":", es solo un comentario.
    assert check_examples_c.parse_block(0, "// archivo de ejemplo\nint main(void) {}").file is None


def test_compare_output_counts_and_matches_lines() -> None:
    assert check_examples_c.compare_output(0, ["1", "2"], "1\n2\n") == []
    assert len(check_examples_c.compare_output(0, ["1"], "2\n3\n")) == 2


@needs_compiler
def test_passes_with_matching_output_aux_files_and_exit_code(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run_main(
        tmp_path,
        capsys,
        HELLO,
        "// archivo: doble.h\nint doble(int n);",
        '// archivo: doble.c\n#include "doble.h"\nint doble(int n) { return 2 * n; }',
        '// con: doble.c\n#include <stdio.h>\n#include "doble.h"\n'
        'int main(void) {\n    printf("%d\\n", doble(4));  // => 8\n}',
        "// código-salida: 3\nint main(void) { return 3; }",
        "// solo-compilar\nint main(void) { for (;;) {} }",
    )
    assert (code, out.count("OK")) == (0, 1), out


@needs_compiler
def test_fails_on_wrong_output_warnings_and_unexpected_exit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, out = run_main(
        tmp_path,
        capsys,
        HELLO.replace("// => 42", "// => 41"),
        "int main(void) { int unused; return 0; }",
        "int main(void) { return 1; }",
        '// archivo: ../fuera.h\nint x;',
        "// archivo: suelto.c\nint f(void) { return nada; }",
        "// código-salida: tres\nint main(void) { return 3; }",
        "#include <stdio.h>\nint main(void) { return getchar() == EOF ? 0 : 1; }",
    )
    assert code == 1
    assert "esperado: '41' | obtenido: '42'" in out
    assert "ERROR AL COMPILAR bloque 1" in out
    assert "terminó con 1 (se esperaba 0)" in out
    assert "ruta no permitida ../fuera.h" in out
    assert "ERROR AL COMPILAR suelto.c (bloque 4)" in out
    assert "ERROR bloque 5: directiva inválida" in out
    # La entrada está cerrada: getchar() da EOF en lugar de quedarse esperando.
    assert "bloque 6" not in out


def test_main_rejects_bad_arguments() -> None:
    assert check_examples_c.main([]) == 2
    assert check_examples_c.main(["no-existe-este-compilador", "x.md"]) == 2
