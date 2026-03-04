@echo off
chcp 65001 >nul 2>&1

REM .appフォルダが無ければ初回セットアップ
if not exist ".app" (
    echo === 初回セットアップを実行しています ===
    echo.

    echo GitHubリポジトリをcloneしています...
    git clone https://github.com/maruchiyo-yamaokaya/kobai-monthly-report-generator.git .app
    if errorlevel 1 (
        echo.
        echo エラー: git cloneに失敗しました。
        echo Git がインストールされているか、リポジトリURLが正しいか確認してください。
        pause
        exit /b 1
    )

    echo 依存関係をインストールしています...
    cd .app
    uv sync
    if errorlevel 1 (
        echo.
        echo エラー: uv syncに失敗しました。
        echo uv がインストールされているか確認してください。
        cd ..
        pause
        exit /b 1
    )
    cd ..

    echo.
    echo === セットアップ完了 ===
    echo.
) else (
    REM 2回目以降: 最新版に更新
    echo === 最新版を確認しています ===
    cd .app
    git pull
    if errorlevel 1 (
        echo.
        echo 警告: 更新の取得に失敗しました。前回のバージョンで実行します。
    )
    uv sync --quiet
    cd ..
    echo.
)

uv run --project .app python .app/main.py
pause
