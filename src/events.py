"""Eventos macroeconômicos curados para cruzar com a série taxa_mutua (2020-2026).

Cada evento tem apenas uma data de referência e metadados descritivos — a janela de
comparação "antes/depois" usada na análise estatística fica em `src/analysis.py`,
não aqui, para manter esta lista só sobre O QUE aconteceu e QUANDO.

Categorias usadas: pandemia, politica_monetaria, cambio, guerra, eleicoes, politica_interna,
choque_oferta, clima, tarifas_publicas.
"""

from __future__ import annotations

EVENTOS = [
    {
        "data": "2020-03-11",
        "nome": "OMS declara pandemia de COVID-19",
        "categoria": "pandemia",
        "descricao": (
            "Choque de demanda/oferta global; Banco Central corta a Selic até a "
            "mínima histórica de 2% a.a. em março/2021."
        ),
    },
    {
        "data": "2021-03-17",
        "nome": "Início do ciclo de alta da Selic",
        "categoria": "politica_monetaria",
        "descricao": (
            "Copom começa a subir os juros (2% -> 13,75% até ago/2022) em resposta "
            "à inflação pós-pandemia."
        ),
    },
    {
        "data": "2021-10-01",
        "nome": "Crise fiscal dos precatórios",
        "categoria": "cambio",
        "descricao": (
            "Discussão sobre driblar o teto de gastos para pagar precatórios piora a "
            "percepção de risco fiscal e deprecia o real."
        ),
    },
    {
        "data": "2022-02-24",
        "nome": "Invasão russa da Ucrânia",
        "categoria": "guerra",
        "descricao": (
            "Choque nos preços de petróleo, gás e grãos; forte pressão de alta sobre "
            "o IGP-M (componente de atacado)."
        ),
    },
    {
        "data": "2022-06-23",
        "nome": "Lei Complementar 194/2022 (teto do ICMS sobre combustíveis e energia)",
        "categoria": "choque_oferta",
        "descricao": (
            "Sequência de reajustes de combustíveis pela Petrobras no início de 2022 "
            "(gasolina +18,8%, diesel +24,9%) pressionou IPCA/INPC até junho; a LC "
            "194/2022, sancionada em 23/06, limita a 17-18% o ICMS sobre combustíveis, "
            "energia, telecom e transporte, revertendo a pressão a partir de julho "
            "(IPCA de -0,68% no mês seguinte)."
        ),
    },
    {
        "data": "2022-10-30",
        "nome": "Eleições gerais — 2º turno",
        "categoria": "eleicoes",
        "descricao": "Eleição presidencial polarizada; incerteza fiscal em torno da transição de governo.",
    },
    {
        "data": "2023-01-08",
        "nome": "Atos golpistas em Brasília",
        "categoria": "politica_interna",
        "descricao": "Invasão das sedes dos Três Poderes; choque de curto prazo na percepção de risco institucional.",
    },
    {
        "data": "2023-08-02",
        "nome": "Início do ciclo de corte da Selic",
        "categoria": "politica_monetaria",
        "descricao": "Copom inicia flexibilização monetária após controle da inflação do choque de 2021-2022.",
    },
    {
        "data": "2024-04-29",
        "nome": "Enchentes no Rio Grande do Sul",
        "categoria": "clima",
        "descricao": (
            "Cheias extremas no RS (fim de abril/maio de 2024) destroem parte da "
            "safra de arroz (-22,9%) e ameaçam ~4% da produção nacional de soja, "
            "pressionando o IGP-M (componente de atacado, mais sensível a choques de "
            "oferta agrícola) para 0,89% em maio e 0,81% em junho."
        ),
    },
    {
        "data": "2024-09-18",
        "nome": "Retomada do aperto monetário",
        "categoria": "politica_monetaria",
        "descricao": "Copom volta a subir a Selic diante de inflação persistente e risco fiscal.",
    },
    {
        "data": "2024-10-06",
        "nome": "Eleições municipais",
        "categoria": "eleicoes",
        "descricao": "Primeiro turno das eleições municipais de 2024.",
    },
    {
        "data": "2024-11-27",
        "nome": "Pacote fiscal e disparada do dólar",
        "categoria": "cambio",
        "descricao": (
            "Reação negativa do mercado ao pacote de corte de gastos do governo; "
            "real se deprecia fortemente, dólar ultrapassa R$6."
        ),
    },
    {
        "data": "2025-06-22",
        "nome": "Ataque dos EUA a instalações nucleares do Irã",
        "categoria": "guerra",
        "descricao": (
            "Escalada do conflito Israel-Irã com participação direta dos EUA; risco "
            "de fechamento do Estreito de Ormuz pressiona o preço do petróleo."
        ),
    },
    {
        "data": "2025-09-01",
        "nome": "Fim do Bônus de Itaipu na conta de luz",
        "categoria": "tarifas_publicas",
        "descricao": (
            "O desconto extraordinário de Itaipu que reduziu as contas de luz em "
            "agosto/2025 (subitem energia elétrica -4,21%) deixa de valer em "
            "setembro, quando o subitem sobe 10,31% — maior impacto individual (0,41 "
            "p.p.) no IPCA do mês, um evento tarifário/regulatório, não um choque "
            "inflacionário mais amplo."
        ),
    },
]
