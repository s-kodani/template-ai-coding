---
type: Decision Record
title: "ADR-0017: MCP Appの検索結果をApp専用ToolでExcel出力する"
description: 全ヒットを本文付きxlsxにするApp専用読み取りTool、XlsxWriter、Host能力に応じた保存方式。
tags: [decision, mcp, mcp-apps, export, api]
status: stable
decision_status: accepted
generated:
  at: "2026-12-06T00:02:18Z"
  by: process:claude-agent
---

# MCP Appの検索結果をApp専用ToolでExcel出力する

## 背景

MCP Appは検索結果を一覧・本文表示するが、手元へ持ち出す手段がなかった。Open WebUIではApp起点のTool呼び出しごとに確認ダイアログが出るため、App側で全ページと本文を集めると呼び出しと確認が件数分発生する。

採用中のOpen WebUI v0.13.1はMCP Appsの`ui/download-file`を実装していない（upstreamはv0.13.4〜v0.13.5で対応）。一方でApp iframeは`allow-downloads`付きで、`_meta.ui.visibility`によるApp専用Toolを扱える。

Issue #167のImplementation Planと本方針（出力範囲・行数・本文列・生成ライブラリ・保存方式）は、依頼者の承認を得てから実装した。

## 決定

- knowledge-mcpに読み取り専用Tool `export_search_results(query)`を追加し、`visibility: ["app"]`と`readOnlyHint`を宣言する。モデルのTool一覧には出さず、Appだけが呼ぶ。
- 検索語の全ヒット（embeddingを持つ全チャンク）を既存と同じexact順位で取得し、本文付きのxlsxを1回の呼び出しで返す。行数上限は設けない。
- xlsxはXlsxWriterで生成し、文字列を数式・URLとして解釈しない。Excelのセル上限を超える本文は切り詰める。
- ファイルはMCP標準のEmbeddedResource（blob）で返す。Gatewayはcontent blockをそのまま中継し、allowlistに完全一致で追加する。
- Appは、Hostが`downloadFile`を広告していれば`ui/download-file`を使い、なければiframe内のBlobと`<a download>`で保存する。
- トレースにはファイル名・件数・サイズだけを記録し、本文とbase64を送らない。Open WebUI拡張のTool観測でも`blob`フィールドをredactする。

## 代替案

- App側で全ページと本文を収集: 呼び出しと確認ダイアログが件数分になるため不採用。
- 表示中ページだけをApp側で出力: 全件・本文の要件を満たさないため不採用。
- openpyxl: 読み書き両対応で、書き込み専用の用途には重い。
- 標準ライブラリでOOXMLを自作: Excelの修復要求などの形式不備を自前で負うため不採用。
- Open WebUIを先に更新して仕様APIだけを使う: 本機能の着手が別更新に依存するため今回は不採用。

## 結果

確認1回で全ヒットを本文付きで保存できる。上限なしの全件出力は小規模ローカルKB（O(N)のexact検索）を前提とし、データが増えてGatewayの30秒やOpen WebUIの60秒を超える場合は、行数上限か非同期出力を再検討する。

現在の仕様は[API](/current/features/api.md)、[UI](/current/features/ui.md)、[バックエンド](/current/features/backend.md)、[トレーシング](/current/features/tracing.md)を参照する。App基盤の判断は[ADR-0015](/decisions/ADR-0015-open-webui-mcp-apps.md)を維持する。
