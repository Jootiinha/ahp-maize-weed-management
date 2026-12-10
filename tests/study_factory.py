"""Estruturas sintéticas; nunca carregadas pelo produto."""


def study_definition():
    """Definição sintética exclusiva dos testes."""
    return {
        "version": 1,
        "id": "novo-estudo",
        "profile": "generic",
        "title": "Novo estudo",
        "participants": [{"id": "P1", "label": "Participante 1", "weight": 1}],
        "alternatives": [
            {"id": "A1", "label": "Alternativa 1"},
            {"id": "A2", "label": "Alternativa 2"},
        ],
        "criteria": [
            {
                "id": "C1",
                "label": "Critério 1",
                "indicators": [
                    {
                        "id": "S1",
                        "label": "Indicador 1",
                        "unit": "unidade",
                        "preference": "min",
                        "conversion": "ratio",
                    },
                ],
            }
        ],
        "questions": [],
        "provenance": {"required": False},
    }
