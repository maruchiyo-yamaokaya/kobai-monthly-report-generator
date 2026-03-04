"""出荷データのプロパティテスト

プロパティ 6: 出荷データの除外フィルタリング
- 出力に倉庫コード 0, 151, 161, 274, 9533 の行が含まれないこと
- 数量（当月在庫数）が0の行が含まれないこと
検証対象: 要件 6.1, 6.2
"""

import io
import pandas as pd
from hypothesis import given, settings
from hypothesis import strategies as st

from main import generate_shipment_data

# --- 定数 ---
EXCLUDED_WAREHOUSE_CODES = {0, 151, 161, 274, 9533}

# --- ストラテジー定義 ---

# 除外対象を含む倉庫コード
warehouse_code_st = st.sampled_from([0, 1, 10, 100, 151, 161, 200, 274, 500, 9533, 9999])

# 倉庫名
warehouse_name_st = st.sampled_from(["本社", "倉庫A", "倉庫B", "札幌", "埼玉", "関西", "静岡", "店舗X", "店舗Y"])

# 区分コード
category_code_st = st.sampled_from([10, 80, 110])

# 当月在庫数（0を含む）
quantity_st = st.integers(min_value=0, max_value=1000)


def build_test_import_df(rows):
    """テスト用インポートDataFrameを構築する。

    rows: list of (倉庫コード, 倉庫名, 区分コード, 当月在庫数)
    """
    records = []
    for i, (wh_code, wh_name, cat_code, qty) in enumerate(rows):
        records.append({
            "倉庫コード": wh_code,
            "倉庫名": wh_name,
            "区分コード": cat_code,
            "商品コード": f"P{i:04d}",
            "商品名": f"商品{i}",
            "単位": "個",
            "入荷数": 10,
            "当月在庫数": qty,
            "在庫単価": 100.0,
            "在庫金額": qty * 100.0,
            "総平均評価単価": 100.0,
            "総平均在庫金額": qty * 100.0,
            "最終仕入評価単価": 100.0,
            "最終仕入在庫金額": qty * 100.0,
        })
    return pd.DataFrame(records)


# 行データ: (倉庫コード, 倉庫名, 区分コード, 当月在庫数)
row_st = st.tuples(warehouse_code_st, warehouse_name_st, category_code_st, quantity_st)

# 1〜50行のインポートデータ
import_data_st = st.lists(row_st, min_size=1, max_size=50)


def parse_shipment_csv(csv_bytes: bytes) -> pd.DataFrame:
    """生成された出荷データCSVをDataFrameとして読み込む。"""
    return pd.read_csv(
        io.BytesIO(csv_bytes),
        encoding="cp932",
    )


@given(rows=import_data_st)
@settings(max_examples=200, deadline=None)
def test_除外倉庫コードが出力に含まれない(rows):
    """出荷データに倉庫コード 0, 151, 161, 274, 9533 の行が含まれないこと。"""
    import_df = build_test_import_df(rows)

    import tempfile, os
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="cp932") as f:
        tmp_path = f.name
    try:
        generate_shipment_data(import_df, tmp_path, ship_date="2026-01-31")
        with open(tmp_path, "rb") as f:
            content = f.read()
        # 出力が空（ヘッダーのみ）の場合はスキップ
        if len(content.strip().split(b"\n")) <= 1:
            return
        result_df = parse_shipment_csv(content)
        if result_df.empty:
            return

        # 除外倉庫コードが含まれていないことを検証
        output_codes = set(result_df["店舗コード"].unique())
        violating = output_codes & EXCLUDED_WAREHOUSE_CODES
        assert len(violating) == 0, (
            f"除外すべき倉庫コードが出力に含まれています: {violating}"
        )
    finally:
        os.unlink(tmp_path)


@given(rows=import_data_st)
@settings(max_examples=200, deadline=None)
def test_数量ゼロの行が出力に含まれない(rows):
    """出荷データに数量（当月在庫数）が0の行が含まれないこと。"""
    import_df = build_test_import_df(rows)

    import tempfile, os
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="cp932") as f:
        tmp_path = f.name
    try:
        generate_shipment_data(import_df, tmp_path, ship_date="2026-01-31")
        with open(tmp_path, "rb") as f:
            content = f.read()
        # 出力が空（ヘッダーのみ）の場合はスキップ
        if len(content.strip().split(b"\n")) <= 1:
            return
        result_df = parse_shipment_csv(content)
        if result_df.empty:
            return

        # 出荷数が0の行が含まれていないことを検証
        zero_qty_rows = result_df[result_df["出荷数"] == 0]
        assert len(zero_qty_rows) == 0, (
            f"数量0の行が {len(zero_qty_rows)} 件出力に含まれています"
        )
    finally:
        os.unlink(tmp_path)
