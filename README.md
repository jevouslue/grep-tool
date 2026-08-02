# 検索ツール
ripgrepによる高速な検索をベースにカスタマイズされた検索ツール  

## パッケージ化
### Windows
```bash
uv run pyinstaller --onefile --noconsole --add-binary="bin/rg.exe;." -n "GrepTool" main.py -y
```

### macOS(Apple Silicon)
```bash
uv run pyinstaller --onefile --noconsole --add-binary="bin/rg:." -n "GrepTool" main.py -y
```