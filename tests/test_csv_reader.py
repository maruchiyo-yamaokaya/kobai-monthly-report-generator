"""CSV読み込み関数のテスト"""

import pytest
import pandas as pd
from pathlib import Path

from main import read_csv_cp932, read_moving_avg, read_last_purchase, read_product_master


@pytest.fixture
def tmp_csv_cp932(tmp_path):
    """cp932エンコーディングのテスト用CSVを作成するヘルパー"""
    def _create(filename: str, content: str, encoding: str = "cp932"):
        filepath = tmp_path / filename
        filepath.write_text(content, encoding=encoding)
        return str(filepath)
    return _create


class TestReadCsvCp932:
    """read_csv_cp932関数のテスト"""

    def test_正常読み込み(self, tmp_csv_cp932):
        """cp932エンコーディングのCSVを正しく読み込めること"""
        path = tmp_csv_cp932("test.csv", "列A,列B\n値1,値2\n")
        df = read_csv_cp932(path)
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 1
        assert list(df.columns) == ["列A", "列B"]

    def test_ファイル不在でシステム終了(self):
        """存在しないファイルを指定するとSystemExitが発生すること"""
        with pytest.raises(SystemExit):
            read_csv_cp932("/nonexistent/path/file.csv")

    def test_エンコーディングエラーでシステム終了(self, tmp_path):
        """cp932でデコードできないファイルでSystemExitが発生すること"""
        filepath = tmp_path / "bad.csv"
        # UTF-8の4バイト絵文字（cp932でデコード不可）を含むファイルを作成
        filepath.write_bytes("列A\n".encode("cp932") + b"\xf0\x9f\x98\x80\n")
        with pytest.raises(SystemExit):
            read_csv_cp932(str(filepath))


class TestReadMovingAvg:
    """read_moving_avg関数のテスト"""

    def test_正常読み込み(self, tmp_csv_cp932):
        """移動平均CSVを正しく読み込めること"""
        content = "倉庫コード,倉庫名,データ区分,商品コード\n000000,共通倉庫,10,0010001\n"
        path = tmp_csv_cp932("移動平均.csv", content)
        df = read_moving_avg(path)
        assert len(df) == 1
        assert "倉庫コード" in df.columns


class TestReadLastPurchase:
    """read_last_purchase関数のテスト"""

    def test_正常読み込み(self, tmp_csv_cp932):
        """最終仕入CSVを正しく読み込めること"""
        content = "倉庫コード,倉庫名,データ区分,商品コード\n000000,共通倉庫,10,0010001\n"
        path = tmp_csv_cp932("最終仕入.csv", content)
        df = read_last_purchase(path)
        assert len(df) == 1


class TestReadProductMaster:
    """read_product_master関数のテスト"""

    def test_正常読み込み_バージョン行スキップ(self, tmp_csv_cp932):
        """商品マスタCSVの1行目（バージョン行）をスキップして読み込めること"""
        content = "\"\\text version='10' \\\"\n商品コード,商品名,単位\n0010001,テスト商品,個\n"
        path = tmp_csv_cp932("商品マスタ.csv", content)
        df = read_product_master(path)
        assert len(df) == 1
        assert "商品コード" in df.columns

    def test_ファイル不在でシステム終了(self):
        """存在しないファイルを指定するとSystemExitが発生すること"""
        with pytest.raises(SystemExit):
            read_product_master("/nonexistent/path/master.csv")
