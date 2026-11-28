# server-properties-diff

Minecraft サーバーの `server.properties` を2つ読み、キーの追加・削除・値の変更を表示する小さなCLIです。ファイルは読み取り専用で扱います。

## 実行

Python 3.10以降が必要です。外部パッケージのインストールはありません。

```powershell
py .\server_properties_diff.py .\old\server.properties .\new\server.properties
```

JSONが必要な場合:

```powershell
py .\server_properties_diff.py .\old\server.properties .\new\server.properties --format json
```

出力例:

```text
Added (1):
  simulation-distance = '10'
Removed (1):
  resource-pack-prompt = 'Accept the pack?'
Changed (1):
  motd: 'My server' -> 'Weekend server'
```

終了コードは差分なしが `0`、差分ありが `1`、読み込みまたは形式エラーが `2` です。自動化では終了コードも確認してください。

## 読み取りルール

空行と `#` / `!` で始まるコメントを無視し、`=`, `:`, または空白でキーと値を分けます。値の先頭にある区切り後の空白は除き、末尾の空白は値として保持します。重複キーや区切りのない行は、行番号付きでエラーにします。UTF-8（BOM付きも可）で読みます。

これは設定値の比較だけを行います。Minecraftのバージョン間互換性、設定の妥当性、サーバー起動の成否は判定しません。Java `.properties` のエスケープや継続行を展開する汎用パーサーでもありません。

## テスト

```powershell
py -m unittest discover -s tests -v
```

MIT License。詳細は [LICENSE](LICENSE) を参照してください。
