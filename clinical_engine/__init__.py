"""Biblioteca de referências da Clinical Engine; não é protocolo clínico validado.
A v0.4 não usa a antiga seleção sequencial de perguntas. dialogue.py gerencia o
objetivo atual; server.clinical_summary apresenta campos para revisão humana.
"""
from pathlib import Path
import json
ROOT=Path(__file__).parent
MODULE=json.loads((ROOT/'hiperdia/has.json').read_text(encoding='utf-8'))
REGISTRY=json.loads((ROOT/'registry.json').read_text(encoding='utf-8'))
