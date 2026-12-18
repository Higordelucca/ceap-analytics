import numpy as np
import pandas as pd

from ceap_analytics.anomalies import FEATURES, build_features, detect, explain


def despesas(n: int = 400, seed: int = 0) -> pd.DataFrame:
    """Gastos normais de táxi espalhados entre 20 deputados e 10 fornecedores."""
    rng = np.random.default_rng(seed)
    return pd.DataFrame(
        {
            "despesa_id": [f"2024-{i:07d}" for i in range(n)],
            "deputado_id": rng.integers(1, 21, n),
            "categoria": "SERVIÇO DE TÁXI, PEDÁGIO E ESTACIONAMENTO",
            "fornecedor_documento": [f"{rng.integers(0, 10):014d}" for _ in range(n)],
            "competencia": pd.Timestamp("2024-01-01")
            + pd.to_timedelta(rng.integers(0, 12, n) * 31, "D"),
            "valor_liquido": rng.lognormal(mean=3.5, sigma=0.4, size=n).round(2),
            "emitida_fim_de_semana": False,
            "data_inconsistente": False,
        }
    )


def com_outlier(df: pd.DataFrame) -> pd.DataFrame:
    outlier = df.iloc[[0]].assign(
        despesa_id="2024-9999999",
        deputado_id=99,
        fornecedor_documento="99999999000199",
        valor_liquido=15_000.0,
        emitida_fim_de_semana=True,
    )
    return pd.concat([df, outlier], ignore_index=True)


def test_build_features_cria_todas_as_colunas():
    feats = build_features(despesas())
    assert set(FEATURES) <= set(feats.columns)
    assert not feats[FEATURES].isna().any().any()


def test_outlier_fica_no_topo_com_motivos():
    result = detect(com_outlier(despesas()))
    topo = result.iloc[0]
    assert topo["despesa_id"] == "2024-9999999"
    assert "percentil 99" in topo["motivos"]
    assert "único deputado" in topo["motivos"]
    # Táxi no fim de semana é esperado, então não vira motivo.
    assert "fim de semana" not in topo["motivos"]
    assert "Valor redondo" in topo["motivos"]
    assert result["rank"].tolist() == list(range(1, len(result) + 1))


def test_detect_e_deterministico():
    df = com_outlier(despesas())
    a, b = detect(df), detect(df)
    pd.testing.assert_frame_equal(a, b)


def test_repeticao_detectada():
    df = despesas(50)
    dup = df.iloc[[0]].assign(despesa_id="2024-8888888")
    feats = build_features(pd.concat([df, dup], ignore_index=True))
    assert feats.loc[feats["despesa_id"] == "2024-8888888", "n_repeticoes"].item() >= 1
    assert "Mesmo valor" in "; ".join(explain(feats.iloc[-1]))


def test_despesa_normal_sem_motivos():
    feats = build_features(despesas(400))
    sem_motivo = feats.apply(lambda r: len(explain(r)) == 0, axis=1).mean()
    assert sem_motivo > 0.5


def test_fim_de_semana_so_conta_em_categoria_incomum():
    df = despesas(20).assign(emitida_fim_de_semana=True)
    df.loc[0, "categoria"] = "DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR"
    feats = build_features(df)
    assert feats["emitida_fim_de_semana"].tolist() == [1] + [0] * 19
