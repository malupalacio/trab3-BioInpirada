import argparse
import csv
import os
import statistics

'''
Para comparar os métodos, são calculadas as seguintes métricas ao longo das execuções:
total de avaliações (Aval.), média, desvio padrão, mediana, melhor e pior fitness,
taxa de sucesso, quantidade média de avaliações até atingir o limiar (Aval→limiar)
e tempos de execução (até o melhor resultado e total).

A comparação final é simples e descritiva: os algoritmos são ordenados pela média
(± desvio padrão) de cada métrica. Não há teste estatístico, então diferenças pequenas
(da ordem do desvio padrão) podem ser fruto do acaso, já que os algoritmos são estocásticos
e as execuções são independentes. O resultado deve ser lido como uma indicação de tendência,
e não como prova de superioridade de um método sobre o outro.
'''

LIMIAR_SUCESSO = 1e-2


def ler(caminho):
    with open(caminho, newline="") as f:
        linhas = list(csv.DictReader(f))
    return {
        "fitness": [float(l["fitness"]) for l in linhas],
        "avaliacoes": int(linhas[0]["avaliacoes"]),
        "aval_ate_limiar": [int(l["aval_ate_limiar"]) for l in linhas if l["aval_ate_limiar"] != ""],
        "tempo_melhor": [float(l["tempo_melhor_s"]) for l in linhas if l.get("tempo_melhor_s")],
        "tempo_total": [float(l["tempo_total_s"]) for l in linhas if l.get("tempo_total_s")],
    }


def coletar_arquivos(pastas):
    arquivos = []
    for pasta in pastas:
        if not os.path.isdir(pasta):
            continue
        for nome_arq in sorted(os.listdir(pasta)):
            if nome_arq.startswith("resultados_") and nome_arq.endswith(".csv"):
                arquivos.append(os.path.join(pasta, nome_arq))
    return sorted(arquivos)


def comparacao_simples(dados):
    """Comparação simples entre os algoritmos, baseada em médias e desvios padrão."""
    print("\n" + "=" * 70)
    print("Comparação simples (média ± desvio padrão)")
    print("=" * 70)

    # 1) Qualidade da solução
    print("\n1) Fitness final (menor é melhor)")
    ranking = sorted(dados.items(), key=lambda kv: statistics.mean(kv[1]["fitness"]))
    for nome, d in ranking:
        m, s = statistics.mean(d["fitness"]), statistics.pstdev(d["fitness"])
        print(f"  {nome:<18}{m:>12.3e} ± {s:.3e}")

    # 2) Taxa de sucesso
    print(f"\n2) Taxa de sucesso (fitness <= {LIMIAR_SUCESSO})")
    taxas = {nome: len(d["aval_ate_limiar"]) / len(d["fitness"]) for nome, d in dados.items()}
    for nome, d in sorted(dados.items(), key=lambda kv: -taxas[kv[0]]):
        print(f"  {nome:<18}{len(d['aval_ate_limiar'])}/{len(d['fitness'])} ({100 * taxas[nome]:.0f}%)")

    # 3) Avaliações até o limiar
    print("\n3) Avaliações até o limiar (só execuções bem-sucedidas; menor é melhor)")
    com_sucesso = {nome: d for nome, d in dados.items() if d["aval_ate_limiar"]}
    if not com_sucesso:
        print("  nenhum algoritmo atingiu o limiar")
    else:
        ranking = sorted(com_sucesso.items(), key=lambda kv: statistics.mean(kv[1]["aval_ate_limiar"]))
        base = statistics.mean(ranking[0][1]["aval_ate_limiar"])
        for nome, d in ranking:
            v = d["aval_ate_limiar"]
            m, s = statistics.mean(v), statistics.pstdev(v)
            aviso = ""
            if len(v) < len(d["fitness"]):
                aviso = f"  [apenas {len(v)}/{len(d['fitness'])} execuções]"
            print(f"  {nome:<18}{m:>10.0f} ± {s:<8.0f}({m / base:.1f}x o melhor){aviso}")
        sem = [nome for nome in dados if nome not in com_sucesso]
        if sem:
            print(f"  sem nenhum sucesso: {', '.join(sem)}")

    # 4) Tempo de execução
    print("\n4) Tempo de execução em segundos (menor é melhor)")
    if all(d["tempo_total"] for d in dados.values()):
        ranking = sorted(dados.items(), key=lambda kv: statistics.mean(kv[1]["tempo_total"]))
        base = statistics.mean(ranking[0][1]["tempo_total"])
        print(f"  {'':<18}{'total':>22}{'até o melhor':>16}")
        for nome, d in ranking:
            tt, tm = d["tempo_total"], d["tempo_melhor"]
            print(f"  {nome:<18}{statistics.mean(tt):>10.4f} ± {statistics.pstdev(tt):<8.4f}"
                  f"{statistics.mean(tm):>10.4f}   ({statistics.mean(tt) / base:.1f}x o mais rápido)")
    else:
        print("  (sem dados de tempo nos CSVs)")

    # Resumo
    print("\nResumo")
    ranking_fit = sorted(dados, key=lambda n: statistics.mean(dados[n]["fitness"]))
    print(f"  Menor fitness médio       : {ranking_fit[0]}")
    max_taxa = max(taxas.values())
    print(f"  Maior taxa de sucesso     : {', '.join(n for n in dados if taxas[n] == max_taxa)} ({100 * max_taxa:.0f}%)")
    if com_sucesso:
        print(f"  Menos avaliações p/ limiar: "
              f"{min(com_sucesso, key=lambda n: statistics.mean(com_sucesso[n]['aval_ate_limiar']))}")
    if all(d["tempo_total"] for d in dados.values()):
        print(f"  Menor tempo total         : "
              f"{min(dados, key=lambda n: statistics.mean(dados[n]['tempo_total']))}")
    print("\nObs.: não há teste estatístico; diferenças menores que o desvio padrão podem ser acaso.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--pastas",
        nargs="+",
        default=["rastrigin-genetico/resultados", "rastrigin-pso/resultados", "resultados"],
        help="pastas onde buscar resultados_*.csv",
    )
    args = ap.parse_args()

    arquivos = coletar_arquivos(args.pastas)
    if not arquivos:
        raise SystemExit(f"Nenhum resultados_*.csv encontrado em: {args.pastas}")

    dados = {}
    for a in arquivos:
        nome = os.path.basename(a)[len("resultados_"):-len(".csv")]
        dados[nome] = ler(a)

    cab = (f"{'Algoritmo':<18}{'Runs':>5}{'Aval.':>7}{'Média':>11}{'Desvio':>11}"
           f"{'Mediana':>11}{'Melhor':>11}{'Pior':>11}{'Sucesso':>9}{'Aval→limiar':>13}")
    print(f"\nFitness final (menor é melhor; sucesso = fitness <= {LIMIAR_SUCESSO})")
    print(cab)
    print("-" * len(cab))
    for nome, d in dados.items():
        f = d["fitness"]
        s = d["aval_ate_limiar"]
        media_aval = f"{statistics.mean(s):.0f}" if s else "-"
        print(f"{nome:<18}{len(f):>5}{d['avaliacoes']:>7}{statistics.mean(f):>11.5f}"
              f"{statistics.pstdev(f):>11.5f}{statistics.median(f):>11.5f}{min(f):>11.5f}"
              f"{max(f):>11.5f}{f'{len(s)}/{len(f)}':>9}{media_aval:>13}")
    print("(Aval→limiar = média de avaliações até atingir o limiar, só entre as execuções que atingiram)")

    if all(d["tempo_total"] for d in dados.values()):
        cab_t = (f"{'Algoritmo':<18}{'Melhor: média':>15}{'mediana':>10}"
                 f"{'Total: média':>15}{'mediana':>10}")
        print("\nTempo de execução (segundos)")
        print(cab_t)
        print("-" * len(cab_t))
        for nome, d in dados.items():
            tm, tt = d["tempo_melhor"], d["tempo_total"]
            print(f"{nome:<18}{statistics.mean(tm):>15.4f}{statistics.median(tm):>10.4f}"
                  f"{statistics.mean(tt):>15.4f}{statistics.median(tt):>10.4f}")
        print("(Melhor = tempo até encontrar o melhor fitness final; Total = duração da execução inteira)")

    comparacao_simples(dados)


if __name__ == "__main__":
    main()