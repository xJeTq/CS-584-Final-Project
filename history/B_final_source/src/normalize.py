"""C/C++ lexical preprocessing for B and C; never execute sample code.

This is a lightweight lexer, not a parser or semantic equivalence check.
Original code must be retained separately for D's evidence line references.
"""
from __future__ import annotations

import re

from src.load_sban import TOKEN

DECOMPILER_NAMES = re.compile(
    r'\b(?:(?P<function>sub_[0-9a-fA-F]+)|(?P<variable>v\d+)|(?P<macro>LODWORD))\b'
)


def normalize_code(code: str) -> str:
    """Remove comments and collapse external whitespace, preserving literals.

    Comment boundaries become spaces so ``int/**/x`` stays two tokens.
    String/character/raw-string contents, API case and numbers are retained.
    """
    if not isinstance(code, str):
        raise TypeError('code must be a string')
    output = []
    end = 0
    space = False
    for match in TOKEN.finditer(code):
        space = space or match.start() > end
        end = match.end()
        token = match.group()
        if token.startswith(('//', '/*')):
            space = True
            continue
        if space and output:
            output.append(' ')
        output.append(token)
        space = False
    return ''.join(output)


def neutralize_decompiler_names(code: str) -> str:
    """Replace only standalone code identifiers, preserving comments/literals."""
    placeholders = {'function': 'DECOMP_FUNCTION', 'variable': 'DECOMP_VARIABLE',
                    'macro': 'DECOMP_MACRO'}

    def replace(match):
        found = DECOMPILER_NAMES.fullmatch(match.group())
        return placeholders[found.lastgroup] if found else match.group()

    return TOKEN.sub(replace, code)


def normalize_neutralized(code: str) -> str:
    return normalize_code(neutralize_decompiler_names(code))


def code_tokens(code: str) -> list[str]:
    """Keep APIs, identifiers, literals, numbers, operators and punctuation."""
    return [m.group() for m in TOKEN.finditer(code)
            if not m.group().startswith(('//', '/*'))]
