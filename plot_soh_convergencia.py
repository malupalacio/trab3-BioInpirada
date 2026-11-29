import csv
import os
import matplotlib.pyplot as plt

PASTAS = [
    "sphere-genetico/resultados",
    "sphere-pso/resultados",
]
PASTA_SAIDA = "sphere-graficos"
NOME_ARQUIVO = "convergencia_completa.png"
LIMIAR_SUCESSO = 1e-2

# Ordem e rótulos amigáveis para a legenda
ORDEM = [
    ("Genetico", "Genético (1.596 aval.)"),
    ("Genetico-Boosted", "Genético-Boosted (51.405 aval.)"),
    ("PSO_sem_migracao", "PSO sem migração (10.200 aval.)"),
    ("PSO_anel", "PSO anel (10.200 aval.)"),
]


def carregar_curvas():
    curvas = {}
    for pasta in PASTAS:
        if not os.path.isdir(pasta):
            continue
        for arq in os.listdir(pasta):
            if arq.startswith("curvas_") and arq.endswith(".csv"):
                nome = arq[len("curvas_"):-len(".csv")]
                caminho = os.path.join(pasta, arq)
                with open(caminho, newline="") as f:
                    linhas = list(csv.DictReader(f))
                curvas[nome] = {
                    "avaliacoes": [int(l["avaliacoes"]) for l in linhas],
                    "media": [float(l["media"]) for l in linhas],
                    "mediana": [float(l["mediana"]) for l in linhas],
                    "desvio": [float(l["desvio"]) if l.get("desvio") not in (None, "") else 0.0 for l in linhas],
                }
    return curvas


def chaves_ordenadas(dicionario):
    conhecidas = [k for k, _ in ORDEM if k in dicionario]
    extras = sorted(k for k in dicionario if k not in conhecidas)
    return conhecidas + extras


def rotulo(nome):
    mapa = dict(ORDEM)
    return mapa.get(nome, nome)


def plotar_convergencia(curvas):
    fig, ax = plt.subplots(figsize=(8.5, 5.2), dpi=150)
    cores = ["#d95f02", "#1b9e77", "#7570b3", "#e7298a"]

    for idx, nome in enumerate(chaves_ordenadas(curvas)):
        c = curvas[nome]
        cor = cores[idx % len(cores)]
        x = c["avaliacoes"]
        y = c["media"]
        s = c["desvio"]
        inf = [max(0.0, m - d) for m, d in zip(y, s)]
        sup = [m + d for m, d in zip(y, s)]

        ax.plot(x, y, label=rotulo(nome), color=cor, linewidth=2)
        if any(v > 0 for v in s):
            ax.fill_between(x, inf, sup, color=cor, alpha=0.16)

    ax.axhline(LIMIAR_SUCESSO, color="gray", linestyle="--", linewidth=1.1, label=f"Limiar ({LIMIAR_SUCESSO})")
    ax.set_yscale("symlog", linthresh=1e-4)
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Avaliações da função objetivo")
    ax.set_ylabel("Melhor fitness (média ± desvio)")
    ax.set_title("Convergência Completa (todas as avaliações)")
    ax.grid(True, which="both", linestyle=":", alpha=0.5)
    ax.legend(loc="upper right", fontsize=8.5)

    plt.tight_layout()
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    saida = os.path.join(PASTA_SAIDA, NOME_ARQUIVO)
    plt.savefig(saida)
    plt.close(fig)
    print(f"Salvo: {saida}")


def main():
    curvas = carregar_curvas()

    if not curvas:
        raise SystemExit("CSVs de curvas não encontrados nas pastas de resultados.")

    plotar_convergencia(curvas)


if __name__ == "__main__":
    main()