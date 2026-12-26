#!/usr/bin/env python3
"""Gera um README.md resumido apenas na raiz do repositório.

O README tem uma tabela com as disciplinas (descrição, número de aulas,
trabalhos/projetos e frequências) e uma lista curta dos trabalhos de cada
disciplina. Não são criados READMEs em subpastas.

Uso:
    python3 .scripts/generate_readmes.py [--dry-run] [--clean]

    --dry-run  mostra o README no terminal em vez de o escrever.
    --clean    remove READMEs gerados automaticamente (pela versão anterior
               deste script) nas subpastas; READMEs escritos à mão são mantidos.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

MARKER = "<!-- gerado automaticamente por scripts/generate_readmes.py -->"
GENERATED_HINTS = (MARKER, "_README gerado automaticamente")

SKIP_DIR_NAMES = {
    "node_modules",
    "__pycache__",
    "__MACOSX",
    "venv",
    "env",
    "build",
    "bin",
    "obj",
    "out",
    "dist",
    "target",
}

COURSES: dict[str, dict[str, str]] = {
    "Bases_de_Dados": {
        "name": "Bases de Dados",
        "summary": "Modelação relacional, SGBD e consultas SQL (SQL Server).",
    },
    "Computacao_Grafica": {
        "name": "Computação Gráfica",
        "summary": "OpenGL moderno em C++: transformações, viewports, 3D, "
        "iluminação e shaders GLSL.",
    },
    "Eng_Software": {
        "name": "Engenharia de Software",
        "summary": "Processos, Scrum, engenharia de requisitos, arquitetura e "
        "projeto de equipa em sprints.",
    },
    "Intel_Artificial": {
        "name": "Inteligência Artificial",
        "summary": "Python/Jupyter, agentes, procura em espaços de estados, "
        "NumPy e redes neuronais.",
    },
    "Programacao_Movel": {
        "name": "Programação de Dispositivos Móveis",
        "summary": "Aplicações Android nativas em Kotlin: atividades, layouts "
        "e armazenamento local.",
    },
    "Teoria_Computacao": {
        "name": "Teoria da Computação",
        "summary": "Autómatos, expressões regulares, gramáticas livres de "
        "contexto e máquinas de Turing (OCaml).",
    },
}

LESSONS_DIR = "Aulas"
EXAMS_DIR = "freqs"
WORK_PATTERN = re.compile(r"^(projeto|pratico|trabalho)", re.IGNORECASE)


def natural_key(path: Path) -> list:
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", path.name)]


def subdirs(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(
        (
            p
            for p in directory.iterdir()
            if p.is_dir()
            and not p.name.startswith(".")
            and p.name not in SKIP_DIR_NAMES
        ),
        key=natural_key,
    )


def url(path: Path) -> str:
    return path.relative_to(ROOT).as_posix().replace(" ", "%20") + "/"


def pretty(name: str) -> str:
    """``Projeto_Final`` -> ``Projeto Final``, ``Pratico1`` -> ``Prático 1``."""
    text = re.sub(r"[_-]+", " ", name)
    text = re.sub(r"(?<=[A-Za-z])(?=\d)", " ", text)
    text = re.sub(r"\bPratico\b", "Prático", text, flags=re.IGNORECASE)
    return " ".join(w if w.isupper() else w[:1].upper() + w[1:] for w in text.split())


def count_lessons(course: Path) -> int:
    lessons = course / LESSONS_DIR
    base = lessons if lessons.is_dir() else course
    dirs = subdirs(base)
    numbered = [d for d in dirs if re.match(r"(?i)aula", d.name)]
    return len(numbered) if numbered or base == course else len(dirs)


def works(course: Path) -> list[Path]:
    return [d for d in subdirs(course) if WORK_PATTERN.match(d.name)]


EXAM_EXTS = {".pdf", ".png", ".jpg", ".jpeg", ".txt", ".md", ".docx"}


def count_exam_files(directory: Path) -> int:
    return sum(
        1
        for p in directory.rglob("*")
        if p.is_file()
        and p.suffix.lower() in EXAM_EXTS
        and p.name != "README.md"
        and not any(
            part.startswith(".") or part in SKIP_DIR_NAMES
            for part in p.relative_to(directory).parts
        )
    )


def build_readme() -> str:
    courses = [ROOT / key for key in COURSES if (ROOT / key).is_dir()]

    lines = [
        "# Repositório académico — 3.º ano, 1.º semestre",
        "",
        "Materiais, exercícios e trabalhos das unidades curriculares do semestre.",
        "",
        "| Disciplina | Descrição | Aulas | Trabalhos | Frequências |",
        "| --- | --- | :---: | --- | :---: |",
    ]
    for course in courses:
        info = COURSES[course.name]
        work_links = (
            ", ".join(f"[{pretty(w.name)}]({url(w)})" for w in works(course)) or "—"
        )
        exams = course / EXAMS_DIR
        exams_cell = (
            f"[{count_exam_files(exams)}]({url(exams)})" if exams.is_dir() else "—"
        )
        lines.append(
            f"| [{info['name']}]({url(course)}) | {info['summary']} "
            f"| {count_lessons(course)} | {work_links} | {exams_cell} |"
        )

    lines += [
        "",
        "## Estrutura",
        "",
        "Cada disciplina segue, em geral, a mesma organização:",
        "",
        "```",
        "Disciplina/",
        "├── Aulas/     # AulaN/: slides, guiões e exercícios de cada aula",
        "├── freqs/     # frequências e exames (incl. anos anteriores)",
        "└── Projeto*/  # trabalhos e projetos para avaliação",
        "```",
        MARKER,
        "",
    ]
    return "\n".join(lines)


def is_generated(readme: Path) -> bool:
    try:
        text = readme.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False
    return any(hint in text for hint in GENERATED_HINTS)


def generated_subreadmes() -> list[Path]:
    return sorted(
        p
        for p in ROOT.rglob("README.md")
        if p.parent != ROOT and ".git" not in p.parts and is_generated(p)
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--dry-run", action="store_true", help="mostra o README em vez de o escrever"
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="remove READMEs gerados automaticamente nas subpastas",
    )
    args = parser.parse_args()

    content = build_readme()
    target = ROOT / "README.md"
    if args.dry_run:
        print(content)
    else:
        target.write_text(content, encoding="utf-8")

    if args.clean:
        for readme in generated_subreadmes():
            rel = readme.relative_to(ROOT)
            if args.dry_run:
                print(f"removeria: {rel}")
            else:
                readme.unlink()
                print(f"removido: {rel}")


if __name__ == "__main__":
    main()
