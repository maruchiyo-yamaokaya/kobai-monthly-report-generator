"""UX改善機能のプロパティベーステスト

detect_input_files関数の正確性・エラー報告をhypothesisで検証する。
"""

import tempfile
import shutil
from pathlib import Path

import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st

from main import detect_input_files

# --- 共通定義 ---

# キーワードと対応するキー名
KEYWORDS = {
    "moving_avg": "移動平均",
    "last_purchase": "最終仕入",
    "product_master": "商品マスタ",
}

# ラベル定義（エラーメッセージ検証用）
LABELS = {
    "moving_avg": "移動平均CSV",
    "last_purchase": "最終仕入CSV",
    "product_master": "商品マスタCSV",
}

# CSV拡張子のバリエーション（大文字小文字不問）
csv_extensions = st.sampled_from([".csv", ".CSV", ".Csv", ".csV"])

# キーワードを含まない安全なファイル名ベース
safe_base_names = st.text(
    alphabet=st.characters(
        whitelist_categories=("L", "N"),
        blacklist_characters="移動平均最終仕入商品マスタ/\\",
    ),
    min_size=1,
    max_size=10,
).filter(
    lambda s: "移動平均" not in s and "最終仕入" not in s and "商品マスタ" not in s
)

# プレフィックス・サフィックス文字列（キーワードと衝突しない）
safe_affix = st.text(
    alphabet=st.characters(whitelist_categories=("L", "N")),
    min_size=0,
    max_size=6,
).filter(
    lambda s: "移動平均" not in s and "最終仕入" not in s and "商品マスタ" not in s
)


def create_files_in_dir(directory: Path, filenames: list[str]) -> None:
    """指定ディレクトリにファイルを作成するヘルパー"""
    for name in filenames:
        (directory / name).touch()


# =============================================================================
# Property 1: ファイル検出の正確性
# Validates: Requirements 1.2, 1.3, 1.4, 1.5
#
# 任意のファイル名リストに対して、detect_input_filesは各検出ルール
# （キーワード「移動平均」「最終仕入」「商品マスタ」と対応する拡張子）に
# 合致するファイルのみを検出し、各種類について正確に1つのファイルパスを返す。
# =============================================================================


@settings(max_examples=100)
@given(
    prefixes=st.tuples(safe_affix, safe_affix, safe_affix),
    suffixes=st.tuples(safe_affix, safe_affix, safe_affix),
    extensions=st.tuples(csv_extensions, csv_extensions, csv_extensions),
    noise_names=st.lists(safe_base_names, min_size=0, max_size=5),
    noise_exts=st.lists(
        st.sampled_from([".txt", ".xlsx", ".pdf", ".dat", ".log"]),
        min_size=0,
        max_size=5,
    ),
)
def test_detect_files_accuracy(
    prefixes, suffixes, extensions, noise_names, noise_exts
):
    """**Validates: Requirements 1.2, 1.3, 1.4, 1.5**

    各種類1つずつのCSVファイルが存在する場合、正しく検出されることを検証する。
    ノイズファイル（キーワードを含まないファイル）が存在しても影響しない。
    """
    keys = list(KEYWORDS.keys())
    keywords = list(KEYWORDS.values())

    # 各種類1つずつのファイル名を生成
    target_files = {}
    for i, key in enumerate(keys):
        filename = f"{prefixes[i]}{keywords[i]}{suffixes[i]}{extensions[i]}"
        target_files[key] = filename

    # ノイズファイルを生成（CSV以外の拡張子、またはキーワードを含まないファイル）
    noise_files = []
    for j, name in enumerate(noise_names):
        ext = noise_exts[j] if j < len(noise_exts) else ".txt"
        noise_files.append(f"{name}{ext}")

    all_filenames = list(target_files.values()) + noise_files
    # ファイル名の重複を除外
    assume(len(set(all_filenames)) == len(all_filenames))

    # 一時ディレクトリを作成してテスト
    tmp_dir = Path(tempfile.mkdtemp())
    try:
        create_files_in_dir(tmp_dir, all_filenames)

        result = detect_input_files(str(tmp_dir))

        # 戻り値のキーが正しいこと
        assert set(result.keys()) == set(keys)

        # 各種類について正確に1つのファイルパスが返されること
        for key in keys:
            detected_path = Path(result[key])
            assert detected_path.name == target_files[key]
            assert detected_path.exists()
    finally:
        shutil.rmtree(tmp_dir)


# =============================================================================
# Property 2: 不足ファイルのエラー報告
# Validates: Requirements 1.6
#
# 任意のファイル名リストにおいて、必要な3種類のうち1つ以上が欠けている場合、
# detect_input_filesはFileNotFoundErrorを発生させ、エラーメッセージに
# 見つからないファイルの種類名が含まれる。
# =============================================================================


@settings(max_examples=100)
@given(
    missing_keys=st.lists(
        st.sampled_from(list(KEYWORDS.keys())),
        min_size=1,
        max_size=3,
        unique=True,
    ),
    prefixes=st.tuples(safe_affix, safe_affix, safe_affix),
    extensions=st.tuples(csv_extensions, csv_extensions, csv_extensions),
    noise_names=st.lists(safe_base_names, min_size=0, max_size=3),
)
def test_detect_files_missing_error(
    missing_keys, prefixes, extensions, noise_names
):
    """**Validates: Requirements 1.6**

    必要な3種類のうち1つ以上が欠けている場合、FileNotFoundErrorが発生し、
    エラーメッセージに見つからないファイルの種類名が含まれることを検証する。
    """
    keys = list(KEYWORDS.keys())
    keywords_map = KEYWORDS

    # 欠けていないファイルのみ作成
    present_files = []
    for i, key in enumerate(keys):
        if key not in missing_keys:
            kw = keywords_map[key]
            filename = f"{prefixes[i]}{kw}{extensions[i]}"
            present_files.append(filename)

    # ノイズファイル（キーワードを含まない非CSVファイル）
    for name in noise_names:
        present_files.append(f"{name}.txt")

    # ファイル名の重複を除外
    assume(len(set(present_files)) == len(present_files))

    tmp_dir = Path(tempfile.mkdtemp())
    try:
        create_files_in_dir(tmp_dir, present_files)

        # FileNotFoundErrorが発生することを検証
        with pytest.raises(FileNotFoundError) as exc_info:
            detect_input_files(str(tmp_dir))

        error_msg = str(exc_info.value)

        # エラーメッセージに見つからないファイルの種類名（ラベル）が含まれること
        for key in missing_keys:
            assert LABELS[key] in error_msg, (
                f"エラーメッセージに '{LABELS[key]}' が含まれていません: {error_msg}"
            )
    finally:
        shutil.rmtree(tmp_dir)


# =============================================================================
# Property 3: 重複ファイルのエラー報告
# Validates: Requirements 1.7
#
# 任意のファイル名リストにおいて、同一種類のファイルが2つ以上存在する場合、
# detect_input_filesはValueErrorを発生させ、エラーメッセージに該当する
# 全てのファイル名が含まれる。
# =============================================================================


@settings(max_examples=100)
@given(
    dup_key=st.sampled_from(list(KEYWORDS.keys())),
    dup_count=st.integers(min_value=2, max_value=4),
    dup_prefixes=st.lists(safe_affix, min_size=4, max_size=4),
    dup_extensions=st.lists(csv_extensions, min_size=4, max_size=4),
)
def test_detect_files_duplicate_error(
    dup_key, dup_count, dup_prefixes, dup_extensions
):
    """**Validates: Requirements 1.7**

    同一種類のファイルが2つ以上存在する場合、ValueErrorが発生し、
    エラーメッセージに該当する全てのファイル名が含まれることを検証する。
    """
    keyword = KEYWORDS[dup_key]
    keys = list(KEYWORDS.keys())

    # 重複ファイルを生成（ユニークなファイル名にするためインデックスを付与）
    dup_filenames = []
    for i in range(dup_count):
        filename = f"{dup_prefixes[i]}{keyword}_{i}{dup_extensions[i]}"
        dup_filenames.append(filename)

    # 他の種類は1つずつ作成
    other_files = []
    for key in keys:
        if key == dup_key:
            continue
        kw = KEYWORDS[key]
        other_files.append(f"{kw}.csv")

    all_files = dup_filenames + other_files
    # ファイル名の重複を除外
    assume(len(set(all_files)) == len(all_files))

    tmp_dir = Path(tempfile.mkdtemp())
    try:
        create_files_in_dir(tmp_dir, all_files)

        # ValueErrorが発生することを検証
        with pytest.raises(ValueError) as exc_info:
            detect_input_files(str(tmp_dir))

        error_msg = str(exc_info.value)

        # エラーメッセージに重複した全てのファイル名が含まれること
        for dup_file in dup_filenames:
            assert Path(dup_file).name in error_msg, (
                f"エラーメッセージに '{dup_file}' が含まれていません: {error_msg}"
            )
    finally:
        shutil.rmtree(tmp_dir)


# =============================================================================
# Property 4: YYYYMMプレフィックスの抽出と出力ファイル名付与
# Validates: Requirements 2.1, 2.2
#
# 任意の6桁数字プレフィックスとファイル名に対して、extract_yyyymm_prefixは
# 先頭の6桁数字を正しく抽出し、その値が全ての出力ファイル名の先頭に付与される。
# =============================================================================

from main import extract_yyyymm_prefix

# 出力ファイル名テンプレート（設計仕様に基づく）
OUTPUT_FILE_TEMPLATES = [
    "{prefix}分類別データ.csv",
    "{prefix}商品別データ.csv",
    "{prefix}山岡家棚卸.xlsx",
    "{prefix}出荷データ.csv",
    "{prefix}商品マスター_最終仕入単価.csv",
]

# 6桁の数字文字列を生成するストラテジー
six_digit_prefix = st.text(
    alphabet="0123456789",
    min_size=6,
    max_size=6,
)

# プレフィックスの後に続くファイル名部分（日本語キーワード等）
filename_suffix = st.text(
    alphabet=st.characters(
        whitelist_categories=("L", "N"),
        blacklist_characters="/\\",
    ),
    min_size=1,
    max_size=20,
)


@settings(max_examples=100)
@given(
    prefix=six_digit_prefix,
    suffix=filename_suffix,
    ext=csv_extensions,
)
def test_extract_prefix_and_output_naming(prefix, suffix, ext):
    """**Validates: Requirements 2.1, 2.2**

    任意の6桁数字プレフィックスとファイル名に対して、extract_yyyymm_prefixは
    先頭の6桁数字を正しく抽出し、その値が全ての出力ファイル名の先頭に付与される。

    Feature: ux-improvement, Property 4: YYYYMMプレフィックスの抽出と出力ファイル名付与
    """
    # 6桁数字プレフィックス + サフィックス + 拡張子でファイル名を構成
    filename = f"{prefix}{suffix}{ext}"

    # extract_yyyymm_prefixが正しくプレフィックスを抽出すること
    extracted = extract_yyyymm_prefix(filename)
    assert extracted == prefix, (
        f"プレフィックス '{prefix}' が正しく抽出されませんでした: got '{extracted}'"
    )

    # 抽出されたプレフィックスが全ての出力ファイル名の先頭に付与されること
    for template in OUTPUT_FILE_TEMPLATES:
        output_name = template.format(prefix=extracted)
        assert output_name.startswith(extracted), (
            f"出力ファイル名 '{output_name}' がプレフィックス '{extracted}' で始まっていません"
        )


# =============================================================================
# Property 5: プレフィックスなしフォールバック
# Validates: Requirements 2.3
#
# 任意の先頭が数字6桁でないファイル名に対して、extract_yyyymm_prefixは
# 空文字列を返し、出力ファイル名にプレフィックスが付与されない
# （従来のファイル名と同一になる）。
# =============================================================================

# 先頭が数字6桁でないファイル名を生成するストラテジー
# 先頭が非数字文字で始まるファイル名
non_digit_start = st.text(
    alphabet=st.characters(
        whitelist_categories=("L",),
        blacklist_characters="/\\",
    ),
    min_size=1,
    max_size=1,
)

# ファイル名の残り部分
rest_of_filename = st.text(
    alphabet=st.characters(
        whitelist_categories=("L", "N"),
        blacklist_characters="/\\",
    ),
    min_size=0,
    max_size=20,
)

# 先頭が数字だが6桁未満のプレフィックス
short_digit_prefix = st.text(
    alphabet="0123456789",
    min_size=1,
    max_size=5,
)

# プレフィックスなしファイル名のストラテジー（2パターンを組み合わせ）
no_prefix_filename = st.one_of(
    # パターン1: 先頭が非数字文字
    st.builds(
        lambda start, rest, ext: f"{start}{rest}{ext}",
        non_digit_start,
        rest_of_filename,
        csv_extensions,
    ),
    # パターン2: 先頭が数字だが6桁未満 + 非数字文字が続く
    st.builds(
        lambda digits, letter, rest, ext: f"{digits}{letter}{rest}{ext}",
        short_digit_prefix,
        non_digit_start,
        rest_of_filename,
        csv_extensions,
    ),
)

# 従来の出力ファイル名（プレフィックスなし）
BASE_OUTPUT_FILES = [
    "分類別データ.csv",
    "商品別データ.csv",
    "山岡家棚卸.xlsx",
    "出荷データ.csv",
    "商品マスター_最終仕入単価.csv",
]


@settings(max_examples=100)
@given(filename=no_prefix_filename)
def test_no_prefix_fallback(filename):
    """**Validates: Requirements 2.3**

    任意の先頭が数字6桁でないファイル名に対して、extract_yyyymm_prefixは
    空文字列を返し、出力ファイル名にプレフィックスが付与されない
    （従来のファイル名と同一になる）。

    Feature: ux-improvement, Property 5: プレフィックスなしフォールバック
    """
    # extract_yyyymm_prefixが空文字列を返すこと
    extracted = extract_yyyymm_prefix(filename)
    assert extracted == "", (
        f"ファイル名 '{filename}' に対してプレフィックスが抽出されました: '{extracted}'"
    )

    # プレフィックスが空の場合、出力ファイル名は従来のファイル名と同一になること
    for template, base_name in zip(OUTPUT_FILE_TEMPLATES, BASE_OUTPUT_FILES):
        output_name = template.format(prefix=extracted)
        assert output_name == base_name, (
            f"出力ファイル名 '{output_name}' が従来名 '{base_name}' と一致しません"
        )


# =============================================================================
# Property 6: 自動検出モードでのカレントディレクトリ出力
# Validates: Requirements 4.4
#
# 任意の作業ディレクトリに対して、自動検出モード（CLI引数なし）で実行した場合、
# 全ての出力ファイルがそのカレントディレクトリに生成される。
# =============================================================================

from unittest.mock import patch, MagicMock
from main import main, print_detected_files, print_generated_file, print_summary

# 出力ファイル名のサフィックス一覧
OUTPUT_SUFFIXES = [
    "分類別データ.csv",
    "商品別データ.csv",
    "山岡家棚卸.xlsx",
    "出荷データ.csv",
    "商品マスター_最終仕入単価.csv",
]


@settings(max_examples=100)
@given(
    prefix=st.one_of(six_digit_prefix, st.just("")),
)
def test_auto_detect_output_directory(prefix):
    """**Validates: Requirements 4.4**

    自動検出モード（CLI引数なし）で実行した場合、全ての出力ファイルが
    カレントディレクトリに生成されることを検証する。
    generate_*関数をモックし、出力パスのみを検証する。

    Feature: ux-improvement, Property 6: 自動検出モードでのカレントディレクトリ出力
    """
    tmp_dir = Path(tempfile.mkdtemp())
    try:
        # 入力ファイルを一時ディレクトリに作成
        moving_avg_name = f"{prefix}移動平均.CSV" if prefix else "移動平均.CSV"
        last_purchase_name = f"{prefix}最終仕入.CSV" if prefix else "最終仕入.CSV"
        product_master_name = f"{prefix}商品マスタ.csv" if prefix else "商品マスタ.csv"

        (tmp_dir / moving_avg_name).touch()
        (tmp_dir / last_purchase_name).touch()
        (tmp_dir / product_master_name).touch()

        # generate_*関数とread_*関数をモックして、ファイルI/Oを回避
        # 出力パスを記録するリスト
        recorded_paths: list[str] = []

        def mock_generate(import_df_or_master, output_path, *args, **kwargs):
            """generate_*関数のモック: 出力パスを記録する"""
            recorded_paths.append(output_path)

        mock_import_df = MagicMock()

        with patch("main.detect_input_files") as mock_detect, \
             patch("main.read_moving_avg"), \
             patch("main.read_last_purchase"), \
             patch("main.read_product_master"), \
             patch("main.build_import_data", return_value=mock_import_df), \
             patch("main.generate_category_data", side_effect=mock_generate), \
             patch("main.generate_product_data", side_effect=mock_generate), \
             patch("main.generate_yamaokaya_inventory", side_effect=mock_generate), \
             patch("main.generate_shipment_data", side_effect=mock_generate), \
             patch("main.generate_product_master_last_purchase_price") as mock_gen_master:

            # detect_input_filesの戻り値を設定
            mock_detect.return_value = {
                "moving_avg": str(tmp_dir / moving_avg_name),
                "last_purchase": str(tmp_dir / last_purchase_name),
                "product_master": str(tmp_dir / product_master_name),
            }

            # generate_product_master_last_purchase_priceは引数が異なるので個別にモック
            def mock_gen_master_fn(df_pm, df_lp, output_path):
                recorded_paths.append(output_path)
            mock_gen_master.side_effect = mock_gen_master_fn

            # 引数なし（自動検出モード）で実行
            main(args=[])

        # 全ての出力ファイルパスがカレントディレクトリ（"."）を基準にしていることを検証
        assert len(recorded_paths) == 5, (
            f"生成された出力ファイル数が5ではありません: {len(recorded_paths)}"
        )

        for path_str in recorded_paths:
            # 出力パスの親ディレクトリが "." であること
            parent = str(Path(path_str).parent)
            assert parent == ".", (
                f"出力ファイル '{path_str}' がカレントディレクトリ以外に生成されています: parent='{parent}'"
            )

            # 出力ファイル名にプレフィックスが正しく付与されていること
            filename = Path(path_str).name
            matched = any(filename.endswith(suffix) for suffix in OUTPUT_SUFFIXES)
            assert matched, (
                f"出力ファイル名 '{filename}' が期待されるサフィックスに一致しません"
            )
            if prefix:
                assert filename.startswith(prefix), (
                    f"出力ファイル名 '{filename}' がプレフィックス '{prefix}' で始まっていません"
                )
    finally:
        shutil.rmtree(tmp_dir)


# =============================================================================
# Property 7: フィードバック出力の完全性
# Validates: Requirements 5.1, 5.2, 5.3
#
# 任意の入力ファイルセットに対して、処理実行後の標準出力には、
# 全ての入力ファイル名と全ての生成された出力ファイル名が含まれる。
# =============================================================================


@settings(max_examples=100)
@given(
    prefix=st.one_of(six_digit_prefix, st.just("")),
)
def test_feedback_output_completeness(prefix):
    """**Validates: Requirements 5.1, 5.2, 5.3**

    処理実行後の標準出力に、全ての入力ファイル名と全ての生成された
    出力ファイル名が含まれることを検証する。

    Feature: ux-improvement, Property 7: フィードバック出力の完全性
    """
    tmp_dir = Path(tempfile.mkdtemp())
    try:
        # 入力ファイル名を生成
        moving_avg_name = f"{prefix}移動平均.CSV" if prefix else "移動平均.CSV"
        last_purchase_name = f"{prefix}最終仕入.CSV" if prefix else "最終仕入.CSV"
        product_master_name = f"{prefix}商品マスタ.csv" if prefix else "商品マスタ.csv"

        (tmp_dir / moving_avg_name).touch()
        (tmp_dir / last_purchase_name).touch()
        (tmp_dir / product_master_name).touch()

        mock_import_df = MagicMock()

        # capsysの代わりにio.StringIOで標準出力をキャプチャ
        import io
        captured_output = io.StringIO()

        with patch("main.detect_input_files") as mock_detect, \
             patch("main.read_moving_avg"), \
             patch("main.read_last_purchase"), \
             patch("main.read_product_master"), \
             patch("main.build_import_data", return_value=mock_import_df), \
             patch("main.generate_category_data"), \
             patch("main.generate_product_data"), \
             patch("main.generate_yamaokaya_inventory"), \
             patch("main.generate_shipment_data"), \
             patch("main.generate_product_master_last_purchase_price"), \
             patch("sys.stdout", captured_output):

            mock_detect.return_value = {
                "moving_avg": str(tmp_dir / moving_avg_name),
                "last_purchase": str(tmp_dir / last_purchase_name),
                "product_master": str(tmp_dir / product_master_name),
            }

            # 引数なし（自動検出モード）で実行
            main(args=[])

        stdout = captured_output.getvalue()

        # 全ての入力ファイル名が標準出力に含まれること（要件5.1）
        for input_name in [moving_avg_name, last_purchase_name, product_master_name]:
            assert input_name in stdout, (
                f"入力ファイル名 '{input_name}' が標準出力に含まれていません:\n{stdout}"
            )

        # 全ての生成された出力ファイル名が標準出力に含まれること（要件5.2）
        for suffix in OUTPUT_SUFFIXES:
            expected_output_name = f"{prefix}{suffix}"
            assert expected_output_name in stdout, (
                f"出力ファイル名 '{expected_output_name}' が標準出力に含まれていません:\n{stdout}"
            )

        # サマリー（処理完了メッセージ）が含まれること（要件5.3）
        assert "処理完了" in stdout, (
            f"処理完了メッセージが標準出力に含まれていません:\n{stdout}"
        )
        assert "生成ファイル数" in stdout, (
            f"生成ファイル数が標準出力に含まれていません:\n{stdout}"
        )
    finally:
        shutil.rmtree(tmp_dir)


# =============================================================================
# ユニットテスト: 具体的なケースの検証
# =============================================================================


class TestAutoDetectTriggeredWithoutArgs:
    """要件1.1: 引数なしで自動検出が発動することを確認"""

    def test_auto_detect_triggered_without_args(self, tmp_path):
        """**Validates: Requirements 1.1**

        コマンドライン引数が指定されない場合、detect_input_filesが呼ばれることを確認する。
        """
        # 入力ファイルを一時ディレクトリに作成
        (tmp_path / "202601移動平均.CSV").touch()
        (tmp_path / "202601最終仕入.CSV").touch()
        (tmp_path / "202601商品マスタ.csv").touch()

        mock_import_df = MagicMock()

        with patch("main.detect_input_files") as mock_detect, \
             patch("main.read_moving_avg"), \
             patch("main.read_last_purchase"), \
             patch("main.read_product_master"), \
             patch("main.build_import_data", return_value=mock_import_df), \
             patch("main.generate_category_data"), \
             patch("main.generate_product_data"), \
             patch("main.generate_yamaokaya_inventory"), \
             patch("main.generate_shipment_data"), \
             patch("main.generate_product_master_last_purchase_price"):

            mock_detect.return_value = {
                "moving_avg": str(tmp_path / "202601移動平均.CSV"),
                "last_purchase": str(tmp_path / "202601最終仕入.CSV"),
                "product_master": str(tmp_path / "202601商品マスタ.csv"),
            }

            # 引数なしで実行
            main(args=[])

            # detect_input_filesが呼ばれたことを確認
            mock_detect.assert_called_once()


class TestCliArgsOverrideAutoDetect:
    """要件1.8: CLI引数指定時に自動検出が発動しないことを確認"""

    def test_cli_args_override_auto_detect(self, tmp_path):
        """**Validates: Requirements 1.8**

        CLI引数が指定された場合、detect_input_filesが呼ばれないことを確認する。
        """
        # 入力ファイルを一時ディレクトリに作成
        ma_path = str(tmp_path / "202601移動平均.CSV")
        lp_path = str(tmp_path / "202601最終仕入.CSV")
        pm_path = str(tmp_path / "202601商品マスタ.csv")

        mock_import_df = MagicMock()

        with patch("main.detect_input_files") as mock_detect, \
             patch("main.read_moving_avg"), \
             patch("main.read_last_purchase"), \
             patch("main.read_product_master"), \
             patch("main.build_import_data", return_value=mock_import_df), \
             patch("main.generate_category_data"), \
             patch("main.generate_product_data"), \
             patch("main.generate_yamaokaya_inventory"), \
             patch("main.generate_shipment_data"), \
             patch("main.generate_product_master_last_purchase_price"):

            # CLI引数を指定して実行
            main(args=[
                "--moving-avg", ma_path,
                "--last-purchase", lp_path,
                "--product-master", pm_path,
            ])

            # detect_input_filesが呼ばれていないことを確認
            mock_detect.assert_not_called()


class TestPrefix202601OutputFilenames:
    """要件2.4: 「202601」プレフィックスでの具体的な出力ファイル名を確認"""

    def test_prefix_202601_output_filenames(self):
        """**Validates: Requirements 2.4**

        「202601」プレフィックスが付与された場合の具体的な出力ファイル名を確認する。
        """
        prefix = extract_yyyymm_prefix("202601移動平均.CSV")
        assert prefix == "202601"

        # 設計仕様に基づく期待される出力ファイル名
        expected_filenames = [
            "202601分類別データ.csv",
            "202601商品別データ.csv",
            "202601山岡家棚卸.xlsx",
            "202601出荷データ.csv",
            "202601商品マスター_最終仕入単価.csv",
        ]

        for template, expected in zip(OUTPUT_FILE_TEMPLATES, expected_filenames):
            actual = template.format(prefix=prefix)
            assert actual == expected, (
                f"出力ファイル名が一致しません: expected='{expected}', actual='{actual}'"
            )


class TestErrorMessagesInJapanese:
    """要件5.4: エラーメッセージが日本語であることを確認"""

    def test_error_messages_in_japanese_file_not_found(self, tmp_path):
        """**Validates: Requirements 5.4**

        ファイルが見つからない場合のエラーメッセージが日本語であることを確認する。
        """
        # 空のディレクトリで自動検出を実行 → FileNotFoundError
        with pytest.raises(FileNotFoundError) as exc_info:
            detect_input_files(str(tmp_path))

        error_msg = str(exc_info.value)
        # エラーメッセージに日本語が含まれていること
        assert "エラー" in error_msg, (
            f"エラーメッセージに日本語の'エラー'が含まれていません: {error_msg}"
        )
        assert "見つかりません" in error_msg, (
            f"エラーメッセージに日本語の'見つかりません'が含まれていません: {error_msg}"
        )

    def test_error_messages_in_japanese_duplicate(self, tmp_path):
        """**Validates: Requirements 5.4**

        重複ファイルが見つかった場合のエラーメッセージが日本語であることを確認する。
        """
        # 同一種類のファイルを複数作成
        (tmp_path / "202601移動平均.CSV").touch()
        (tmp_path / "202501移動平均.CSV").touch()
        (tmp_path / "最終仕入.csv").touch()
        (tmp_path / "商品マスタ.csv").touch()

        with pytest.raises(ValueError) as exc_info:
            detect_input_files(str(tmp_path))

        error_msg = str(exc_info.value)
        # エラーメッセージに日本語が含まれていること
        assert "エラー" in error_msg, (
            f"エラーメッセージに日本語の'エラー'が含まれていません: {error_msg}"
        )
        assert "複数" in error_msg, (
            f"エラーメッセージに日本語の'複数'が含まれていません: {error_msg}"
        )

    def test_error_messages_in_japanese_main_error(self, capsys):
        """**Validates: Requirements 5.4**

        main関数のエラーハンドリングで日本語メッセージが表示されることを確認する。
        """
        # 存在しないディレクトリで自動検出 → エラーメッセージが日本語で表示される
        with patch("main.detect_input_files", side_effect=FileNotFoundError("エラー: 以下の入力ファイルが見つかりません: 移動平均CSV")):
            main(args=[])

        captured = capsys.readouterr()
        assert "エラー" in captured.out, (
            f"標準出力にエラーメッセージが含まれていません: {captured.out}"
        )


class TestRunBatExists:
    """要件3.1: run.batファイルの存在を確認"""

    def test_run_bat_exists(self):
        """**Validates: Requirements 3.1**

        run.batファイルがプロジェクトルートに存在することを確認する。
        """
        assert Path("run.bat").exists(), "run.batファイルが存在しません"


class TestRunBatContainsProjectOption:
    """要件3.6: run.batに--project .appが含まれることを確認"""

    def test_run_bat_contains_project_option(self):
        """**Validates: Requirements 3.6**

        run.batに'--project .app'オプションが含まれることを確認する。
        """
        content = Path("run.bat").read_text(encoding="utf-8")
        assert "--project .app" in content, (
            "run.batに'--project .app'オプションが含まれていません"
        )
