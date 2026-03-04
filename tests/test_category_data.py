"""分類別データ生成のプロパティテスト

プロパティ 3: 分類別データの集計整合性
- 各倉庫の合計行が区分コード10+80+110の合計と一致する
- 出力行数が倉庫数×4である
検証対象: 要件 3.2, 3.3, 3.5
"""

import io
import pandas as pd
from hypothesis import given, settings
from hypothesis import strategies as st

from main import generate_category_data


# --- ストラテジー定義 ---

# 区分コードは10/80/110のいずれか
category_codes = st.sampled_from([10, 80, 110])

# 倉庫名はcp932エンコード可能な文字のみ使用
warehouse_name_st = st.sampled_from(["倉庫A", "倉庫B", "倉庫C", "倉庫D", "倉庫E", "本社", "札幌", "埼玉", "関西"])

# 倉庫コードと倉庫名のペア
warehouse_st = st.tuples(
    st.integers(min_value=1, max_value=9999),
    warehouse_name_st,
)


def build_import_df(warehouses, rows_per_warehouse):
    """テスト用インポートDataFrameを構築する。

    各倉庫に対して指定された行数分のデータを生成する。
    """
    records = []
    for (wh_code, wh_name), rows in zip(warehouses, rows_per_warehouse):
        for code, amount in rows:
            records.append({
                "倉庫コード": wh_code,
                "倉庫名": wh_name,
                "区分コード": code,
                "商品コード": f"P{len(records):04d}",
                "商品名": f"商品{len(records)}",
                "単位": "個",
                "入荷数": 0,
                "当月在庫数": 0,
                "在庫単価": 0.0,
                "在庫金額": float(amount),
                "総平均評価単価": 0.0,
                "総平均在庫金額": 0.0,
                "最終仕入評価単価": 0.0,
                "最終仕入在庫金額": 0.0,
            })
    return pd.DataFrame(records)


# 各倉庫の行データ: (区分コード, 在庫金額) のリスト
row_data_st = st.lists(
    st.tuples(category_codes, st.integers(min_value=0, max_value=10_000_000)),
    min_size=1,
    max_size=20,
)

# 1〜5倉庫、各倉庫に1〜20行のデータ
import_data_st = st.integers(min_value=1, max_value=5).flatmap(
    lambda n: st.tuples(
        st.lists(warehouse_st, min_size=n, max_size=n, unique_by=lambda x: x[0]),
        st.lists(row_data_st, min_size=n, max_size=n),
    )
)


def parse_category_csv(csv_bytes: bytes) -> pd.DataFrame:
    """生成されたCSVバイト列をDataFrameとして読み込む。"""
    return pd.read_csv(
        io.BytesIO(csv_bytes),
        header=None,
        names=["倉庫名", "区分コード", "在庫金額"],
        encoding="cp932",
    )


@given(data=import_data_st)
@settings(max_examples=100, deadline=None)
def test_合計行は区分コード別合計と一致する(data):
    """各倉庫の合計行の在庫金額が、区分コード10+80+110の合計と一致すること。"""
    warehouses, rows_per_warehouse = data
    import_df = build_import_df(warehouses, rows_per_warehouse)

    # CSVをメモリ上に生成
    output = io.BytesIO()
    output_path = "/dev/stdout"  # ダミー（実際にはStringIOで代替）

    # 一時ファイルに書き出して読み戻す
    import tempfile, os
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="cp932") as f:
        tmp_path = f.name
    try:
        generate_category_data(import_df, tmp_path)
        with open(tmp_path, "rb") as f:
            result_df = parse_category_csv(f.read())
    finally:
        os.unlink(tmp_path)

    n_warehouses = len(warehouses)

    # 各倉庫の4行ブロックを検証
    for i in range(n_warehouses):
        block = result_df.iloc[i * 4 : (i + 1) * 4]
        # 区分コード10, 80, 110の行
        val_10 = block.iloc[0]["在庫金額"]
        val_80 = block.iloc[1]["在庫金額"]
        val_110 = block.iloc[2]["在庫金額"]
        # 合計行
        val_total = block.iloc[3]["在庫金額"]

        assert val_total == val_10 + val_80 + val_110, (
            f"倉庫 {block.iloc[0]['倉庫名']}: 合計行 {val_total} != "
            f"10({val_10}) + 80({val_80}) + 110({val_110}) = {val_10 + val_80 + val_110}"
        )


@given(data=import_data_st)
@settings(max_examples=100, deadline=None)
def test_出力行数は倉庫数の4倍(data):
    """出力行数が倉庫数×4であること。"""
    warehouses, rows_per_warehouse = data
    import_df = build_import_df(warehouses, rows_per_warehouse)

    import tempfile, os
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="cp932") as f:
        tmp_path = f.name
    try:
        generate_category_data(import_df, tmp_path)
        with open(tmp_path, "rb") as f:
            result_df = parse_category_csv(f.read())
    finally:
        os.unlink(tmp_path)

    n_warehouses = len(warehouses)
    assert len(result_df) == n_warehouses * 4, (
        f"出力行数 {len(result_df)} != 倉庫数 {n_warehouses} × 4 = {n_warehouses * 4}"
    )
