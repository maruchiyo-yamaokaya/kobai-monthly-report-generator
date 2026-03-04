"""ExcelマクロからPythonへの移行スクリプト

3つのCSV入力ファイル（移動平均、最終仕入、商品マスタ）を読み込み、
5つの出力ファイルを生成する。
"""

import argparse
import os
import re
import sys
from pathlib import Path

import pandas as pd


def detect_input_files(directory: str = ".") -> dict[str, str]:
    """カレントディレクトリから入力CSVファイルを自動検出する。

    ファイル名に含まれるキーワードと拡張子（.csv、大文字小文字不問）で
    移動平均CSV、最終仕入CSV、商品マスタCSVを検出する。

    Args:
        directory: 検索対象ディレクトリ（デフォルト: カレントディレクトリ）

    Returns:
        {"moving_avg": "パス", "last_purchase": "パス", "product_master": "パス"}

    Raises:
        FileNotFoundError: 必要なファイルが見つからない場合
        ValueError: 同一種類のファイルが複数見つかった場合
    """
    # 検出ルール: キー名、日本語キーワード、表示用ラベル
    file_types = {
        "moving_avg": ("移動平均", "移動平均CSV"),
        "last_purchase": ("最終仕入", "最終仕入CSV"),
        "product_master": ("商品マスタ", "商品マスタCSV"),
    }

    dir_path = Path(directory)
    # ディレクトリ内の全ファイルを取得（サブディレクトリは除外）
    all_files = [f for f in dir_path.iterdir() if f.is_file()]

    detected: dict[str, list[str]] = {key: [] for key in file_types}

    for f in all_files:
        # 拡張子が.csvかどうかを大文字小文字不問でチェック
        if f.suffix.lower() != ".csv":
            continue
        for key, (keyword, _label) in file_types.items():
            if keyword in f.name:
                detected[key].append(str(f))

    # 重複チェック: 同一種類のファイルが複数見つかった場合
    duplicates = []
    for key, (_keyword, label) in file_types.items():
        if len(detected[key]) > 1:
            file_list = ", ".join(Path(p).name for p in detected[key])
            duplicates.append(f"{label}に該当するファイルが複数見つかりました: {file_list}")
    if duplicates:
        raise ValueError("エラー: " + "; ".join(duplicates))

    # 不足チェック: 必要なファイルが見つからない場合
    missing = []
    for key, (_keyword, label) in file_types.items():
        if len(detected[key]) == 0:
            missing.append(label)
    if missing:
        raise FileNotFoundError(
            "エラー: 以下の入力ファイルが見つかりません: " + ", ".join(missing)
        )

    # 各種類1つずつ見つかった場合、パスのdictを返す
    return {key: detected[key][0] for key in file_types}


def extract_yyyymm_prefix(filename: str) -> str:
    """ファイル名先頭から6桁の数字（YYYYMMプレフィックス）を抽出する。

    正規表現 ``^(\\d{6})`` でファイル名先頭から6桁の数字を抽出する。
    見つからない場合は空文字列を返す。

    Args:
        filename: ファイル名（パスではなくファイル名部分）

    Returns:
        6桁の数字文字列。見つからない場合は空文字列。
    """
    match = re.match(r"^(\d{6})", filename)
    return match.group(1) if match else ""

def print_detected_files(files: dict[str, str]) -> None:
    """検出された入力ファイル情報を表示する。

    キー "moving_avg", "last_purchase", "product_master" に対応する
    日本語ラベルとファイル名を表示する。

    Args:
        files: detect_input_files() の戻り値（キー→ファイルパスのdict）
    """
    # キーと日本語ラベルの対応
    labels = {
        "moving_avg": "移動平均CSV",
        "last_purchase": "最終仕入CSV",
        "product_master": "商品マスタCSV",
    }
    print("=== 入力ファイル ===")
    for key, label in labels.items():
        if key in files:
            # ファイルパスからファイル名部分のみ表示
            filename = os.path.basename(files[key])
            print(f"  {label}: {filename}")


def print_generated_file(filepath: str) -> None:
    """生成されたファイル名を表示する。

    Args:
        filepath: 生成されたファイルのパス
    """
    # ファイル名部分のみ表示
    filename = os.path.basename(filepath)
    print(f"  生成: {filename}")


def print_summary(generated_files: list[str]) -> None:
    """処理完了サマリーを表示する。

    生成ファイル数とカレントディレクトリのパスを表示する。

    Args:
        generated_files: 生成されたファイルパスのリスト
    """
    print("=== 処理完了 ===")
    print(f"  生成ファイル数: {len(generated_files)}")
    print(f"  出力先: {os.path.abspath('.')}")



def read_csv_cp932(filepath: str) -> pd.DataFrame:
    """cp932エンコーディングでCSVファイルを読み込む。

    Args:
        filepath: CSVファイルのパス

    Returns:
        読み込んだDataFrame

    Raises:
        SystemExit: ファイル不在またはエンコーディングエラー時
    """
    path = Path(filepath)
    if not path.exists():
        print(f"エラー: ファイルが見つかりません: {filepath}", file=sys.stderr)
        sys.exit(1)
    try:
        df = pd.read_csv(filepath, encoding="cp932", encoding_errors="strict")
        return df
    except UnicodeDecodeError as e:
        print(f"エラー: ファイルのエンコーディングが不正です（cp932でデコードできません）: {filepath}", file=sys.stderr)
        sys.exit(1)





def read_moving_avg(filepath: str) -> pd.DataFrame:
    """移動平均CSVを読み込む。"""
    return read_csv_cp932(filepath)


def read_last_purchase(filepath: str) -> pd.DataFrame:
    """最終仕入CSVを読み込む。"""
    return read_csv_cp932(filepath)


def read_product_master(filepath: str) -> pd.DataFrame:
    """商品マスタCSVを読み込む（1行目のバージョン行をスキップ）。"""
    path = Path(filepath)
    if not path.exists():
        print(f"エラー: ファイルが見つかりません: {filepath}", file=sys.stderr)
        sys.exit(1)
    try:
        df = pd.read_csv(filepath, encoding="cp932", skiprows=1, encoding_errors="strict")
        return df
    except UnicodeDecodeError as e:
        print(f"エラー: ファイルのエンコーディングが不正です（cp932でデコードできません）: {filepath}", file=sys.stderr)
        sys.exit(1)

def build_import_data(
    df_moving_avg: pd.DataFrame,
    df_last_purchase: pd.DataFrame,
    df_product_master: pd.DataFrame,
) -> pd.DataFrame:
    """3つのCSVデータからインポートDataFrameを構築する。

    VBAの「インポート」シートに相当する中間データを構築する。
    移動平均CSVから基本列を抽出し、最終仕入CSVから評価単価・在庫金額を結合し、
    商品マスタから区分コード・単位をVLOOKUP相当で取得する。
    区分コードに基づいて在庫単価・在庫金額を計算する。

    Args:
        df_moving_avg: 移動平均CSV DataFrame
        df_last_purchase: 最終仕入CSV DataFrame
        df_product_master: 商品マスタCSV DataFrame

    Returns:
        インポートDataFrame（14列）
    """
    # 移動平均CSVから基本列を抽出
    # VBA: A列=倉庫コード, B列=倉庫名, D列=商品コード, E列=商品名,
    #       G列=入荷数, K列=在庫数, L列=評価単価, M列=在庫金額
    import_df = df_moving_avg[["倉庫コード", "倉庫名", "商品コード", "商品名",
                                "入荷数", "在庫数", "評価単価", "在庫金額"]].copy()
    import_df.columns = ["倉庫コード", "倉庫名", "商品コード", "商品名",
                          "入荷数", "当月在庫数", "総平均評価単価", "総平均在庫金額"]

    # 最終仕入CSVから評価単価・在庫金額を結合（行の並び順が同一前提）
    import_df["最終仕入評価単価"] = df_last_purchase["評価単価"].values
    import_df["最終仕入在庫金額"] = df_last_purchase["在庫金額"].values

    # 商品マスタからVLOOKUP相当で区分コード（商品区分１コード）と単位を取得
    # 商品マスタの商品コードをキーにしたルックアップテーブルを作成
    master_lookup = df_product_master[["商品コード", "商品区分１コード", "単位"]].copy()
    master_lookup = master_lookup.drop_duplicates(subset="商品コード", keep="first")

    # 商品コードをキーとして左結合（マスタに存在しない場合はNaN）
    import_df = import_df.merge(
        master_lookup,
        on="商品コード",
        how="left",
    )
    import_df.rename(columns={"商品区分１コード": "区分コード"}, inplace=True)

    # 在庫単価・在庫金額の計算（区分コード判定）
    # 区分コード=10 → 総平均評価単価/総平均在庫金額
    # 区分コード≠10 → 最終仕入評価単価/最終仕入在庫金額
    is_category_10 = import_df["区分コード"] == 10
    import_df["在庫単価"] = import_df["最終仕入評価単価"].copy()
    import_df.loc[is_category_10, "在庫単価"] = import_df.loc[is_category_10, "総平均評価単価"]
    import_df["在庫金額"] = import_df["最終仕入在庫金額"].copy()
    import_df.loc[is_category_10, "在庫金額"] = import_df.loc[is_category_10, "総平均在庫金額"]

    # 設計書のカラム順に並べ替え
    return import_df[["倉庫コード", "倉庫名", "区分コード", "商品コード", "商品名",
                       "単位", "入荷数", "当月在庫数", "在庫単価", "在庫金額",
                       "総平均評価単価", "総平均在庫金額", "最終仕入評価単価", "最終仕入在庫金額"]]

def generate_category_data(import_df: pd.DataFrame, output_path: str) -> None:
    """分類別データCSVを生成する。

    倉庫コードごとにグループ化し、区分コード10/80/110の在庫金額を集計する。
    各倉庫につき4行（区分コード10、80、110、合計）を出力する。

    Args:
        import_df: インポートDataFrame
        output_path: 出力CSVファイルパス
    """
    # 商品コード空行をスキップ
    df = import_df[import_df["商品コード"].notna() & (import_df["商品コード"] != "")].copy()

    # 倉庫コードの出現順序を保持
    warehouse_order = df["倉庫コード"].unique()

    rows: list[tuple[str, str, float]] = []
    for wh_code in warehouse_order:
        wh_df = df[df["倉庫コード"] == wh_code]
        wh_name = wh_df["倉庫名"].iloc[0]

        # 区分コード10/80/110ごとの在庫金額を集計
        total_10 = wh_df.loc[wh_df["区分コード"] == 10, "在庫金額"].sum()
        total_80 = wh_df.loc[wh_df["区分コード"] == 80, "在庫金額"].sum()
        total_110 = wh_df.loc[wh_df["区分コード"] == 110, "在庫金額"].sum()

        rows.append((wh_name, "10", total_10))
        rows.append((wh_name, "80", total_80))
        rows.append((wh_name, "110", total_110))
        # 合計行: 区分コード欄は空欄
        rows.append((wh_name, "", total_10 + total_80 + total_110))

    # ヘッダーなしCSVとして出力
    result_df = pd.DataFrame(rows, columns=["倉庫名", "区分コード", "在庫金額"])
    # 在庫金額を整数として出力（小数点なし）
    result_df["在庫金額"] = result_df["在庫金額"].astype(int)
    result_df.to_csv(output_path, index=False, header=False, encoding="cp932")

def generate_product_data(import_df: pd.DataFrame, output_path: str) -> None:
    """商品別データCSVを生成する。

    倉庫コード 0, 151, 161, 274 を除外し、商品コード空行をスキップする。
    インポートデータの列を商品別データのヘッダーにマッピングして出力する。

    Args:
        import_df: インポートDataFrame
        output_path: 出力CSVファイルパス
    """
    # 除外倉庫コード
    excluded_codes = {0, 151, 161, 274}

    # 商品コード空行をスキップ
    df = import_df[import_df["商品コード"].notna() & (import_df["商品コード"] != "")].copy()

    # 除外倉庫コードをフィルタリング
    df = df[~df["倉庫コード"].isin(excluded_codes)]

    # VBAのマッピングに従い列名を変換して出力
    result_df = pd.DataFrame({
        "得意先コード": df["倉庫コード"].values,
        "得意先名": df["倉庫名"].values,
        "区分コード": df["区分コード"].values,
        "商品コード": df["商品コード"].values,
        "商品名": df["商品名"].values,
        "純売上数量": df["当月在庫数"].values,
        "単価": df["在庫単価"].values,
        "純売上額": df["在庫金額"].values,
    })

    # ヘッダー付きCSVとして出力
    result_df.to_csv(output_path, index=False, encoding="cp932")

def generate_yamaokaya_inventory(import_df: pd.DataFrame, output_path: str) -> None:
    """山岡家棚卸データをExcelファイル（.xlsx）として生成する。

    4シート構成: 札幌(274), 埼玉(151), 関西(161), 静岡産業社倉庫(9533)
    各シートに該当倉庫コードの行のみをフィルタリングし、商品コード空行をスキップする。

    Args:
        import_df: インポートDataFrame
        output_path: 出力Excelファイルパス（.xlsx）
    """
    # シート定義: (シート名, 倉庫コード)
    sheets = [
        ("札幌", 274),
        ("埼玉", 151),
        ("関西", 161),
        ("静岡産業社倉庫", 9533),
    ]

    # 出力カラム
    columns = ["倉庫コード", "倉庫名", "商品コード", "商品名", "単位",
               "当月在庫数", "在庫単価", "在庫金額"]
    # 出力時のヘッダー名（在庫金額→計）
    header_names = ["倉庫コード", "倉庫名", "商品コード", "商品名", "単位",
                    "当月在庫数", "在庫単価", "計"]

    # 商品コード空行をスキップ
    df = import_df[import_df["商品コード"].notna() & (import_df["商品コード"] != "")].copy()

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        for sheet_name, wh_code in sheets:
            sheet_df = df[df["倉庫コード"] == wh_code][columns].copy()
            sheet_df.columns = header_names
            sheet_df.to_excel(writer, sheet_name=sheet_name, index=False)




def generate_shipment_data(import_df: pd.DataFrame, output_path: str, ship_date: str = "") -> None:
    """出荷データCSVを生成する。

    倉庫コード 0, 151, 161, 274, 9533 を除外し、数量0の行を除外する。
    店舗（倉庫コード）変更時に伝票Noをインクリメントし、
    1伝票あたり99行制限を超えた場合に新伝票Noを採番する。

    Args:
        import_df: インポートDataFrame
        output_path: 出力CSVファイルパス
        ship_date: 出荷日（文字列）
    """
    # 除外倉庫コード
    excluded_codes = {0, 151, 161, 274, 9533}

    # 商品コード空行をスキップ
    df = import_df[import_df["商品コード"].notna() & (import_df["商品コード"] != "")].copy()

    # 除外倉庫コードをフィルタリング
    df = df[~df["倉庫コード"].isin(excluded_codes)]

    # 数量（当月在庫数）が0の行を除外
    df = df[df["当月在庫数"] != 0]

    # 伝票No採番
    slip_no = 1
    line_count = 0
    prev_warehouse = None

    rows = []
    for _, row in df.iterrows():
        current_warehouse = row["倉庫コード"]

        # 店舗変更時に伝票Noをインクリメント
        if prev_warehouse is not None and current_warehouse != prev_warehouse:
            slip_no += 1
            line_count = 0

        # 99行制限
        if line_count >= 99:
            slip_no += 1
            line_count = 0

        rows.append({
            "出荷日": ship_date,
            "伝票No": slip_no,
            "出荷先コード": "0000",
            "店舗コード": current_warehouse,
            "店舗名": row["倉庫名"],
            "区分コード": row["区分コード"],
            "商品コード": row["商品コード"],
            "商品名": row["商品名"],
            "出荷数": row["当月在庫数"],
            "単価": row["在庫単価"],
            "金額": row["在庫金額"],
        })

        line_count += 1
        prev_warehouse = current_warehouse

    result_df = pd.DataFrame(rows)
    result_df.to_csv(output_path, index=False, encoding="cp932")

def generate_product_master_last_purchase_price(
    df_product_master: pd.DataFrame,
    df_last_purchase: pd.DataFrame,
    output_path: str,
) -> None:
    """商品マスター最終仕入単価CSVを生成する。

    商品区分1が80（備品）または110（消耗品）の商品のみを対象とし、
    UCで始まる商品コードを除外する。最終仕入CSVからデータ区分=10の行の
    評価単価を取得し、仕入がない場合は商品マスターの既存仕入単価を使用する。
    商品マスターの全65列を出力し、30列目（在庫単価）と31列目（仕入単価）に
    最終仕入単価を設定する。

    Args:
        df_product_master: 商品マスタCSV DataFrame（skiprows=1で読み込み済み）
        df_last_purchase: 最終仕入CSV DataFrame
        output_path: 出力CSVファイルパス
    """
    # 最終仕入CSVからデータ区分=10の行の評価単価をルックアップテーブルとして構築
    # VBA: データ区分(C列)=10 かつ 商品コード(D列)一致 → 評価単価(L列)
    last_purchase_prices = (
        df_last_purchase[df_last_purchase["データ区分"] == 10]
        .drop_duplicates(subset="商品コード", keep="last")
        .set_index("商品コード")["評価単価"]
    )

    # 商品マスタの列名リスト（位置ベースでアクセスするため）
    cols = df_product_master.columns.tolist()

    # VBAのヘッダー行（固定文字列）
    header_line = (
        "商品コード,商品名,システム区分,マスター区分,在庫管理,実績管理,"
        "単位,入数,規格・型番,色,ｻｲｽﾞ,商品区分１コード,商品区分２コード,"
        "商品区分３コード,商品区分４コード,商品区分５コード,税区分,税込区分,"
        "単価小数桁,数量小数桁,標準価格,原価,売価１,売価２,売価３,売価４,"
        "売価５,倉庫コード,主仕入先コード,在庫単価,仕入単価,売上計算式,"
        "仕入計算式,商品項目１,商品項目２,商品項目３,使用区分,商品ｺｰﾄﾞ2,"
        "商品ｺｰﾄﾞ3,入数小数桁,箱数小数桁,数量端数,有効期間開始日,"
        "有効期間終了日,コメント,商品名２,単位区分２入数,単位区分２単位,"
        "単位区分２単位コメント,単位区分３入数,単位区分３単位,"
        "単位区分３単位コメント,単位区分４入数,単位区分４単位,"
        "単位区分４単位コメント,単位区分５入数,単位区分５単位,"
        "単位区分５単位コメント,売上単位区分,仕入単位区分,ロット管理,"
        "仕入税込区分,売上税種別,仕入税種別,税種別切替"
    )

    # 商品区分1コード（12列目=インデックス11）の列名
    category_col = cols[11]  # 商品区分１コード
    # 商品コード（1列目=インデックス0）の列名
    product_code_col = cols[0]  # 商品コード
    # 仕入単価（31列目=インデックス30）の列名
    purchase_price_col = cols[30]  # 仕入単価

    # フィルタリング: UCで始まる商品コードを除外
    df = df_product_master[
        ~df_product_master[product_code_col].astype(str).str.startswith("UC")
    ].copy()

    # フィルタリング: 商品区分1が80（備品）または110（消耗品）のみ
    df = df[df[category_col].isin([80, 110])].copy()

    # 最終仕入単価の取得と設定
    # 各商品コードに対して最終仕入CSVからデータ区分=10の評価単価を取得
    # 仕入がない場合は商品マスターの既存仕入単価（31列目）を使用
    product_codes = df[product_code_col].astype(str)
    last_prices = product_codes.map(last_purchase_prices)

    # 仕入がない場合は既存の仕入単価を使用
    fallback = pd.Series(df[purchase_price_col].values, index=last_prices.index)
    last_prices = last_prices.fillna(fallback)

    # 30列目（在庫単価=インデックス29）と31列目（仕入単価=インデックス30）に設定
    stock_price_col = cols[29]  # 在庫単価
    df.loc[:, stock_price_col] = last_prices.values
    df.loc[:, purchase_price_col] = last_prices.values

    # VBAと同じヘッダー行付きCSVとして出力
    # VBAでは1行目に "\text version='10' \" を出力し、2行目にヘッダーを出力
    with open(output_path, "w", encoding="cp932") as f:
        # VBAのヘッダー行
        f.write('"\\text version=\'10\' \\"\n')
        f.write(header_line + "\n")
        # データ行を出力
        df.to_csv(f, index=False, header=False, lineterminator="\n")



def parse_args(args: list[str] | None = None) -> argparse.Namespace:
    """コマンドライン引数を解析する。"""
    parser = argparse.ArgumentParser(
        description="ExcelマクロのVBAビジネスロジックをPythonで実行する"
    )
    parser.add_argument(
        "--moving-avg", required=False, default=None,
        help="移動平均CSVファイルのパス"
    )
    parser.add_argument(
        "--last-purchase", required=False, default=None,
        help="最終仕入CSVファイルのパス"
    )
    parser.add_argument(
        "--product-master", required=False, default=None,
        help="商品マスタCSVファイルのパス"
    )
    return parser.parse_args(args)


def main(args: list[str] | None = None) -> None:
    """メイン処理フロー。

    引数が全てNoneの場合は自動検出モードで動作し、
    フィードバック出力（入力ファイル情報・生成ファイル名・サマリー）を表示する。
    エラー時は日本語メッセージを表示する。
    """
    try:
        parsed = parse_args(args)

        # 引数が全てNoneの場合 → 自動検出モード
        if parsed.moving_avg is None and parsed.last_purchase is None and parsed.product_master is None:
            detected = detect_input_files()
            moving_avg_path = detected["moving_avg"]
            last_purchase_path = detected["last_purchase"]
            product_master_path = detected["product_master"]

            # 入力ファイル情報を表示
            print_detected_files(detected)
        else:
            # 引数が一部でも指定されている場合、未指定分はエラー
            missing = []
            if parsed.moving_avg is None:
                missing.append("--moving-avg")
            if parsed.last_purchase is None:
                missing.append("--last-purchase")
            if parsed.product_master is None:
                missing.append("--product-master")
            if missing:
                raise ValueError(f"エラー: 以下の引数が指定されていません: {', '.join(missing)}")

            moving_avg_path = parsed.moving_avg
            last_purchase_path = parsed.last_purchase
            product_master_path = parsed.product_master

            # CLI引数モードでも入力ファイル情報を表示
            files_dict = {
                "moving_avg": moving_avg_path,
                "last_purchase": last_purchase_path,
                "product_master": product_master_path,
            }
            print_detected_files(files_dict)

        # YYYYMMプレフィックスを抽出
        prefix = extract_yyyymm_prefix(os.path.basename(moving_avg_path))

        # CSV読み込み
        df_moving_avg = read_moving_avg(moving_avg_path)
        df_last_purchase = read_last_purchase(last_purchase_path)
        df_product_master = read_product_master(product_master_path)

        # インポートデータ構築
        import_df = build_import_data(df_moving_avg, df_last_purchase, df_product_master)

        # 出力先ディレクトリ（自動検出モード時はカレントディレクトリ、CLI引数時は入力ファイルと同じディレクトリ）
        if parsed.moving_avg is None:
            output_dir = Path(".")
        else:
            output_dir = Path(parsed.moving_avg).parent

        # 生成ファイルリスト
        generated_files: list[str] = []

        # 処理中ヘッダー表示
        print()
        print("=== 処理中 ===")

        # 分類別データ生成
        category_path = str(output_dir / f"{prefix}分類別データ.csv")
        generate_category_data(import_df, category_path)
        print_generated_file(category_path)
        generated_files.append(category_path)

        # 商品別データ生成
        product_path = str(output_dir / f"{prefix}商品別データ.csv")
        generate_product_data(import_df, product_path)
        print_generated_file(product_path)
        generated_files.append(product_path)

        # 山岡家棚卸データ生成
        yamaokaya_path = str(output_dir / f"{prefix}山岡家棚卸.xlsx")
        generate_yamaokaya_inventory(import_df, yamaokaya_path)
        print_generated_file(yamaokaya_path)
        generated_files.append(yamaokaya_path)

        # 出荷データ生成
        shipment_path = str(output_dir / f"{prefix}出荷データ.csv")
        generate_shipment_data(import_df, shipment_path)
        print_generated_file(shipment_path)
        generated_files.append(shipment_path)

        # 商品マスター最終仕入単価生成
        master_price_path = str(output_dir / f"{prefix}商品マスター_最終仕入単価.csv")
        generate_product_master_last_purchase_price(
            df_product_master, df_last_purchase, master_price_path,
        )
        print_generated_file(master_price_path)
        generated_files.append(master_price_path)

        # サマリー表示
        print()
        print_summary(generated_files)

    except FileNotFoundError as e:
        print(f"\nエラー: {e}")
    except ValueError as e:
        print(f"\nエラー: {e}")


if __name__ == "__main__":
    main()
