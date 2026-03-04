"""インポートデータ構築関数のテスト"""

import pytest
import pandas as pd
import numpy as np

from main import build_import_data


@pytest.fixture
def sample_moving_avg():
    """テスト用の移動平均DataFrame"""
    return pd.DataFrame({
        "倉庫コード": [1, 1, 2],
        "倉庫名": ["倉庫A", "倉庫A", "倉庫B"],
        "データ区分": [10, 10, 10],
        "商品コード": ["P001", "P002", "P003"],
        "商品名": ["商品1", "商品2", "商品3"],
        "繰越在庫": [0, 0, 0],
        "入荷数": [100, 200, 300],
        "出荷数": [0, 0, 0],
        "現品数": [0, 0, 0],
        "仮出荷残": [0, 0, 0],
        "在庫数": [50, 60, 70],
        "評価単価": [1000.0, 2000.0, 3000.0],
        "在庫金額": [50000.0, 120000.0, 210000.0],
        "発注残数": [0, 0, 0],
        "受注残数": [0, 0, 0],
        "月数": [0, 0, 0],
        "ロケーションNo": ["", "", ""],
    })


@pytest.fixture
def sample_last_purchase():
    """テスト用の最終仕入DataFrame"""
    return pd.DataFrame({
        "倉庫コード": [1, 1, 2],
        "倉庫名": ["倉庫A", "倉庫A", "倉庫B"],
        "データ区分": [10, 10, 10],
        "商品コード": ["P001", "P002", "P003"],
        "商品名": ["商品1", "商品2", "商品3"],
        "繰越在庫": [0, 0, 0],
        "入荷数": [100, 200, 300],
        "出荷数": [0, 0, 0],
        "現品数": [0, 0, 0],
        "仮出荷残": [0, 0, 0],
        "在庫数": [50, 60, 70],
        "評価単価": [1100.0, 2200.0, 3300.0],
        "在庫金額": [55000.0, 132000.0, 231000.0],
        "発注残数": [0, 0, 0],
        "受注残数": [0, 0, 0],
        "月数": [0, 0, 0],
        "ロケーションNo": ["", "", ""],
    })


@pytest.fixture
def sample_product_master():
    """テスト用の商品マスタDataFrame（skiprows=1後の状態）"""
    return pd.DataFrame({
        "商品コード": ["P001", "P002", "P003"],
        "商品名": ["商品1", "商品2", "商品3"],
        "システム区分": [0, 0, 0],
        "マスター区分": [0, 0, 0],
        "在庫管理": [0, 0, 0],
        "実績管理": [0, 0, 0],
        "単位": ["個", "箱", "kg"],
        "入数": [0, 0, 0],
        "規格・型番": ["", "", ""],
        "色": ["", "", ""],
        "ｻｲｽﾞ": ["", "", ""],
        "商品区分１コード": [10, 80, 110],
    })


class TestBuildImportData:
    """build_import_data関数のテスト"""

    def test_基本列の抽出(self, sample_moving_avg, sample_last_purchase, sample_product_master):
        """移動平均CSVから基本列が正しく抽出されること"""
        result = build_import_data(sample_moving_avg, sample_last_purchase, sample_product_master)
        assert list(result["倉庫コード"]) == [1, 1, 2]
        assert list(result["倉庫名"]) == ["倉庫A", "倉庫A", "倉庫B"]
        assert list(result["商品コード"]) == ["P001", "P002", "P003"]
        assert list(result["商品名"]) == ["商品1", "商品2", "商品3"]
        assert list(result["入荷数"]) == [100, 200, 300]
        assert list(result["当月在庫数"]) == [50, 60, 70]

    def test_総平均値の抽出(self, sample_moving_avg, sample_last_purchase, sample_product_master):
        """総平均評価単価・総平均在庫金額が正しく抽出されること"""
        result = build_import_data(sample_moving_avg, sample_last_purchase, sample_product_master)
        assert list(result["総平均評価単価"]) == [1000.0, 2000.0, 3000.0]
        assert list(result["総平均在庫金額"]) == [50000.0, 120000.0, 210000.0]

    def test_最終仕入値の結合(self, sample_moving_avg, sample_last_purchase, sample_product_master):
        """最終仕入評価単価・最終仕入在庫金額が正しく結合されること"""
        result = build_import_data(sample_moving_avg, sample_last_purchase, sample_product_master)
        assert list(result["最終仕入評価単価"]) == [1100.0, 2200.0, 3300.0]
        assert list(result["最終仕入在庫金額"]) == [55000.0, 132000.0, 231000.0]

    def test_VLOOKUP相当_区分コード取得(self, sample_moving_avg, sample_last_purchase, sample_product_master):
        """商品マスタから区分コードが正しく取得されること"""
        result = build_import_data(sample_moving_avg, sample_last_purchase, sample_product_master)
        assert list(result["区分コード"]) == [10, 80, 110]

    def test_VLOOKUP相当_単位取得(self, sample_moving_avg, sample_last_purchase, sample_product_master):
        """商品マスタから単位が正しく取得されること"""
        result = build_import_data(sample_moving_avg, sample_last_purchase, sample_product_master)
        assert list(result["単位"]) == ["個", "箱", "kg"]

    def test_マスタ不在の商品コードはNaN(self, sample_moving_avg, sample_last_purchase):
        """商品マスタに存在しない商品コードの区分コード・単位はNaNになること"""
        # P002が商品マスタに存在しない
        master = pd.DataFrame({
            "商品コード": ["P001", "P003"],
            "商品名": ["商品1", "商品3"],
            "システム区分": [0, 0],
            "マスター区分": [0, 0],
            "在庫管理": [0, 0],
            "実績管理": [0, 0],
            "単位": ["個", "kg"],
            "入数": [0, 0],
            "規格・型番": ["", ""],
            "色": ["", ""],
            "ｻｲｽﾞ": ["", ""],
            "商品区分１コード": [10, 110],
        })
        result = build_import_data(sample_moving_avg, sample_last_purchase, master)
        assert result["区分コード"].iloc[0] == 10
        assert pd.isna(result["区分コード"].iloc[1])  # P002はNaN
        assert result["区分コード"].iloc[2] == 110
        assert pd.isna(result["単位"].iloc[1])  # P002はNaN

    def test_カラム構成(self, sample_moving_avg, sample_last_purchase, sample_product_master):
        """出力DataFrameのカラム構成が設計書通りであること"""
        result = build_import_data(sample_moving_avg, sample_last_purchase, sample_product_master)
        expected_columns = [
            "倉庫コード", "倉庫名", "区分コード", "商品コード", "商品名",
            "単位", "入荷数", "当月在庫数", "在庫単価", "在庫金額",
            "総平均評価単価", "総平均在庫金額", "最終仕入評価単価", "最終仕入在庫金額",
        ]
        assert list(result.columns) == expected_columns

    def test_行数の保持(self, sample_moving_avg, sample_last_purchase, sample_product_master):
        """入力の行数が保持されること"""
        result = build_import_data(sample_moving_avg, sample_last_purchase, sample_product_master)
        assert len(result) == len(sample_moving_avg)


class TestInventoryPriceCalculation:
    """在庫単価・在庫金額の計算ロジックのテスト（要件 2.4, 2.5, 2.6, 2.7）"""

    def test_区分コード10は総平均値を使用(self, sample_moving_avg, sample_last_purchase, sample_product_master):
        """区分コード=10の場合、在庫単価=総平均評価単価、在庫金額=総平均在庫金額"""
        result = build_import_data(sample_moving_avg, sample_last_purchase, sample_product_master)
        # P001: 区分コード=10
        row = result[result["商品コード"] == "P001"].iloc[0]
        assert row["在庫単価"] == row["総平均評価単価"] == 1000.0
        assert row["在庫金額"] == row["総平均在庫金額"] == 50000.0

    def test_区分コード80は最終仕入値を使用(self, sample_moving_avg, sample_last_purchase, sample_product_master):
        """区分コード=80の場合、在庫単価=最終仕入評価単価、在庫金額=最終仕入在庫金額"""
        result = build_import_data(sample_moving_avg, sample_last_purchase, sample_product_master)
        # P002: 区分コード=80
        row = result[result["商品コード"] == "P002"].iloc[0]
        assert row["在庫単価"] == row["最終仕入評価単価"] == 2200.0
        assert row["在庫金額"] == row["最終仕入在庫金額"] == 132000.0

    def test_区分コード110は最終仕入値を使用(self, sample_moving_avg, sample_last_purchase, sample_product_master):
        """区分コード=110の場合、在庫単価=最終仕入評価単価、在庫金額=最終仕入在庫金額"""
        result = build_import_data(sample_moving_avg, sample_last_purchase, sample_product_master)
        # P003: 区分コード=110
        row = result[result["商品コード"] == "P003"].iloc[0]
        assert row["在庫単価"] == row["最終仕入評価単価"] == 3300.0
        assert row["在庫金額"] == row["最終仕入在庫金額"] == 231000.0

    def test_マスタ不在の場合は最終仕入値を使用(self, sample_moving_avg, sample_last_purchase):
        """区分コードがNaN（マスタ不在）の場合、最終仕入値が使用されること"""
        # 空の商品マスタ
        master = pd.DataFrame({
            "商品コード": pd.Series([], dtype=str),
            "商品名": pd.Series([], dtype=str),
            "システム区分": pd.Series([], dtype=int),
            "マスター区分": pd.Series([], dtype=int),
            "在庫管理": pd.Series([], dtype=int),
            "実績管理": pd.Series([], dtype=int),
            "単位": pd.Series([], dtype=str),
            "入数": pd.Series([], dtype=int),
            "規格・型番": pd.Series([], dtype=str),
            "色": pd.Series([], dtype=str),
            "ｻｲｽﾞ": pd.Series([], dtype=str),
            "商品区分１コード": pd.Series([], dtype=int),
        })
        result = build_import_data(sample_moving_avg, sample_last_purchase, master)
        # 全行が最終仕入値を使用
        assert list(result["在庫単価"]) == [1100.0, 2200.0, 3300.0]
        assert list(result["在庫金額"]) == [55000.0, 132000.0, 231000.0]
