# リリースログ

## v?.?.? (未確定)

- **Changed**: Dockerの起動時にLangfuseのコンテナが自動起動しないようにした。使うときは`make -C infra langfuse-up`（または`up`）で起動する。設定は次回の`langfuse-up`でコンテナが再作成されたときに反映される（[インフラ](/current/infrastructure.md)）。

- **Fixed**: Open WebUI imageのTrivy HIGH 2件を修正するため、pypdfを7.2.0（CVE-2026-150312）、transformersを5.25.0（CVE-2026-145808）へ更新した。transformersの要求に合わせ、huggingface-hub 2.8.0、tokenizers 0.23.3、kernels 0.19.3、tomlkit 0.15.3も固定した（[インフラ](/current/infrastructure.md)）。

- **Fixed**: ホストからLangfuse UI（`localhost:3000`）に接続できない問題を修正。`langfuse-web`を全ネットワークで待ち受けさせ、`observability`へ転送された接続が拒否されないようにした（[インフラ](/current/infrastructure.md)）。

- **Changed**: LangfuseのClickHouse内部診断ログにTTLを付けた。`trace_log`は1日、`text_log`など主要な`system.*_log`は3日で削除し、ローカル環境でディスクを使い切らないようにする。Langfuseのトレースは対象外（[インフラ](/current/infrastructure.md)）。

- **Added**: MCP Appに「Excelでダウンロード」を追加。App専用の読み取りTool `export_search_results`が検索語の全ヒットを本文付きのxlsxにし、確認1回で保存できる（[UI](/current/features/ui.md)、[API](/current/features/api.md)、[ADR-0017](/decisions/ADR-0017-mcp-app-excel-export.md)）。

- **Fixed**: Open WebUIをv0.13.1へ更新し、応答ストリーミング中に同じMCP Appが繰り返し再読み込みされる問題を解消。OAuth保存retryとトレースhookを維持し、更新前backupと上流DB migrationの手順を明記した（[UI](/current/features/ui.md)、[インフラ](/current/infrastructure.md)）。

- **Changed**: Gateway公開側を公式Python MCP SDKへ移し、core2026-07-28と従来2025-11-25に対応。下流FastMCP・Token Exchange・MCP Appsを維持し、MCPエラーをSDKのJSON-RPC形式へ移した（[API](/current/features/api.md)、[ADR-0016](/decisions/ADR-0016-gateway-sdk-dual-protocol.md)）。

- **Fixed**: Open WebUIのSSO更新猶予を30秒へ調整し、300秒tokenの連続更新を抑制。SQLite競合などの保存失敗では同じ更新結果の保存を最大3回試し、失敗時の`None`参照とMCP認証エラーの連鎖を修正（[認証認可](/current/features/authentication.md)）

- **Fixed**: Open WebUI imageのTrivy HIGH/CRITICAL失敗を修正するため、OSと認証・文書処理・ML系の修正版を明示的に固定した。CPU版PyTorchの互換構成と`pip check`を維持し、setuptools同梱の古いライブラリも更新した（[インフラ](/current/infrastructure.md)）。
- **Added**: MCP Appsでナレッジ検索の順位・タイトル・類似度・抜粋・出典とチャンク本文を表示する。`search_knowledge`の`offset`とpaginationにより、20件を超える検索結果を5・10・20件ずつサーバー側から取得できる（[UI](/current/features/ui.md)、[API](/current/features/api.md)）。
- **Changed**: 標準Chat UIをOpen WebUI v0.13.0へ移行し、MCP接続先を管理者登録へ統一した。Keycloak SSO、role別接続表示、Gateway Token Exchange、Langfuseの1ターン1traceを維持し、Appの後続操作は独立traceにする。既存realmには専用client / scopeだけを冪等同期し、Keycloakデータの初回volume移行でユーザー識別子を維持する（[認証認可](/current/features/authentication.md)、[ADR-0015](/decisions/ADR-0015-open-webui-mcp-apps.md)）。
- **Changed**: GatewayがTool metadata、全content、structuredContent、isErrorと認証付きApps ResourceのHTML / MIME / CSPを保持する。ResourceはroleとURI完全一致allowlistで制限する。検索ページはHNSW探索上限に依存しないexact距離順位を使い、総件数・snapshotは導入しない（[API](/current/features/api.md)、[検索バックエンド](/current/features/backend.md)）。
- **Fixed**: `uv audit`で検出されたdnspythonの過大なメモリ・CPU消費（GHSA-vvf4-9x63-8xvv）とOpenTelemetry APIのtraceparent解析DoS（GHSA-mf5v-w3w3-f6cg）を解消した。ルートlockをdnspython 2.9.2、OpenTelemetry API / SDK 1.45.2へ更新し、互換性が必要なinstrumentation / asyncpg / semantic-conventionsだけ0.66b2へ揃えた。GatewayのAPI 1.45.2は維持し、Open WebUIもOTel系だけを修正版の固定構成へ更新した（[インフラ](/current/infrastructure.md)、[トレーシング](/current/features/tracing.md)）。

- **Fixed**: `uv audit` がルート lock の `authlib==1.7.2`（16 advisories、修正 1.9.0 / 1.9.1）、`dnspython==2.8.0`（GHSA-45c3-73f7-pv4m、修正 2.9.0）、`joserfc==1.7.4`（GHSA-jpxq-7h8p-2q76 / GHSA-9pg5-8c7x-5hfx、修正 1.7.5 / 1.7.6）で security ジョブを落としていた。それぞれ `1.9.1` / `2.9.1` / `1.7.7` へ更新した（[インフラ](/current/infrastructure.md)、[ADR-0010](/decisions/ADR-0010-devsecops-pattern-a.md)）
- **Fixed**: `uv audit` がルート lock の `fastmcp`/`fastmcp-slim==3.4.7`（GHSA-7xgj-8392-5q4r、修正 3.4.10 / 4.1.2）、`filelock==3.32.4`（3 advisories、修正 4.2.1）、`opentelemetry-api==1.44.0`（GHSA-xcq7-p3pf-p88h、修正 1.45.1）で security ジョブを落としていた。FastMCP は 3.4.x の `3.4.11`（`pyproject` に `<4`）、filelock は `4.2.4`（virtualenv の `filelock<5` 内）、OpenTelemetry は api/sdk を `1.45.1` へ揃えた。gateway は対象パッケージなし（api は既に 1.45.1）（[インフラ](/current/infrastructure.md)、[ADR-0010](/decisions/ADR-0010-devsecops-pattern-a.md)）
- **Fixed**: `uv audit` がルート lock の `aiohttp==3.14.3`（8 advisories、修正 3.14.4）、`certifi==2026.7.22`（compromised emSign root CA、修正 2026.10.19）、`virtualenv==21.14.5`（4 advisories、修正 21.14.9）で security ジョブを落としていた。それぞれ `3.14.5` / `2026.10.23` / `21.14.13` へ更新した。gateway lock の `certifi` も同じ advisory のため揃えた（[インフラ](/current/infrastructure.md)、[ADR-0010](/decisions/ADR-0010-devsecops-pattern-a.md)）
- **Fixed**: E2E Nightly の `e2e-full` が Chainlit の HTTP 待ち受け前に `page.goto` し、`ERR_SOCKET_NOT_CONNECTED` で間欠失敗することがあった。Chainlit に `/login` healthcheck を付け、`make -C infra up` が `docker compose up --wait` する。logout 直後の `ERR_ABORTED` は `goto_chainlit` が再試行する（断言は弱めない）（[インフラ](/current/infrastructure.md)）
- **Fixed**: ユーザーが接続済み MCP ツールを1つ名指ししても `tool_choice=auto` だと LLM が `web-search__search_web` を呼ばず、呼んでも URL / エラーを返信から落とすことがあった。名指し時は最初の generate だけその function を必須にし、ツール結果の URL / `error` は省略時に返信へ足し、nightly 失敗時は返信本文とコンテナログを残す（[UI 機能](/current/features/ui.md)、[インフラ](/current/infrastructure.md)）
- **Fixed**: `uv audit` がルート lock の `mcp==1.29.1`（GHSA-84m7-p3x7-pcfv / CVE-2026-59951）で security ジョブを落としていた。1.x の修正版 `1.30.0` へ更新した。gateway lock は同じ advisory の 2.x 脆弱範囲である `2.1.1` のまま `pyproject` の `>=2.3.0` と乖離していたため `2.3.0` に合わせた（[インフラ](/current/infrastructure.md)、[ADR-0010](/decisions/ADR-0010-devsecops-pattern-a.md)）
- **Fixed**: `uv audit` がルート lock の `multidict==6.7.1`（GHSA-54p9-h82j-f925）で security ジョブを落としていた。`6.9.1` へ更新した（[インフラ](/current/infrastructure.md)、[ADR-0010](/decisions/ADR-0010-devsecops-pattern-a.md)）
- **Fixed**: Dependabot が `gateway/pyproject.toml` だけを更新する PR で、PR Workflow が `Refs #<issue>` 不足により失敗していた。`pyproject.toml` / `uv.lock` のみの変更は Issue 参照を必須にしない（[インフラ](/current/infrastructure.md)）
- **Fixed**: `uv audit` がルート lock の pyjwt / urllib3 / virtualenv の既知 CVE で security ジョブを落としていた。修正版へ更新した（[インフラ](/current/infrastructure.md)、[ADR-0010](/decisions/ADR-0010-devsecops-pattern-a.md)）
- **Added**: Chainlit の Keycloak ログインからチャット 1 ターンまでを Playwright スモーク（`e2e/`、`make -C infra e2e`）で確認できるようにした。既定の `uv run pytest` と PR の quality ジョブでは実行しない（[インフラ](/current/infrastructure.md)、[UI 機能](/current/features/ui.md)）
- **Added**: 直結 MCP クライアント（Inspector / Cursor 等）が Keycloak の認可コード + PKCE（匿名 DCR）で knowledge-mcp / web-search-mcp に接続できるようにした。MCP は Resource Server のまま JWT を検証し、Chainlit → Gateway の Token Exchange は残す。Keycloak を 26.6.4 へ上げた。README の Inspector 手順も OAuth を正、`mcp_dev_token.py` をフォールバックにした（[認証認可](/current/features/authentication.md)、[ADR-0014](/decisions/ADR-0014-mcp-direct-three-legged-oauth.md)、[インフラ](/current/infrastructure.md)）
- **Fixed**: Chainlit のログインが生きたままアイドルすると Gateway MCP が `Forbidden: Not authenticated for MCP tools` のまま復旧しなかった問題を直した。Keycloak が refresh token を拒否したら保存トークンを削除し、403 で再ログインを促す。5xx / 接続失敗は一時障害として保存トークンを残す。ツール実行中の再接続失敗でチャットターンが落ちない（[認証認可](/current/features/authentication.md)、[UI 機能](/current/features/ui.md)）
- **Changed**: Keycloak realm に SSO セッション寿命（Idle 8 時間 / Max 10 時間）と `accessTokenLifespan` を明示し、Chainlit の `user_session_timeout` を SSO Max 以下（10 時間）に設定した。Idle は相対期限のため差は残るが、失効時は再ログインを促す（[認証認可](/current/features/authentication.md)、[インフラ](/current/infrastructure.md)）
- **Added**: Brave Search API ベースの `web-search-mcp` を Gateway 経由で追加。realm role `web-search-reader` で `dev`（knowledge + web-search）、`dev2`（web-search のみ）、`readerless`（どちらも不可）をローカル検証できる（[API 契約](/current/features/api.md)、[認証認可](/current/features/authentication.md)、[インフラ](/current/infrastructure.md)）
- **Fixed**: Langfuse に送信する OTel Resource の `service.name` を Compose でサービス別に設定し、Chainlit は `chainlit`、MCP サーバーは `knowledge-mcp` として `unknown_service` を解消した（[トレーシング](/current/features/tracing.md)、[インフラ](/current/infrastructure.md)）
- **Changed**: `ingest-langflow` の既定対象を `data/ingest/` から OKF Knowledge Bundle の `docs/` へ変更し、旧ディレクトリを削除した。任意パスの `FILES` 指定は維持する（[Ingest](/current/features/ingest.md)）
- **Fixed**: Langflow API Ingest で異なるディレクトリの同名ファイルを同時投入しても、Files API の upload path ごとに正しいホスト相対 `source` / `document_id` を保持する。basename fallback は投入対象内で一意な場合だけ使う（[Ingest](/current/features/ingest.md)）
- **Fixed**: `ingest-langflow` と `import-langflow` をどちら順で実行しても、同じ Collection chunk がホストパス文書と `langflow:` / Untitled の両方に載らないようにした。ホストパス側を残し、UI Ingest のみの fallback は従来どおり載せる（[Ingest](/current/features/ingest.md)）
- **Changed**: チャット開始時のサーバー側 Gateway auto-connect をやめた。接続はプラグ UI の `POST /mcp`（ページ読込の seed、または My MCPs の再接続）だけ。ゴミ箱で削除したあと新規チャットしても裏で再接続しない（[UI 機能](/current/features/ui.md)、[認証認可](/current/features/authentication.md)、[ADR-0012](/decisions/ADR-0012-mcp-gateway-resource-server.md)）
- **Fixed**: 再ログイン後に My MCPs が `connecting` のままになり、チャットで Gateway ツールが LLM に載らない問題を直した。`on_chat_start` が `mcp_tools` を消さない。既存セッション再利用時は tools を載せ直し、同一セッションの並行 connect を直列化する（[UI 機能](/current/features/ui.md)）
- **Changed**: Chainlit の Gateway 発見を単一 `MCP_GATEWAY_URL` から Registry `gateways[].url`（複数可）へ移した。My MCPs の表示は `via {host:port}`。未使用の `MCP_SERVER_URL` / `MCP_BEARER_TOKEN` / `CHAINLIT_HOST` / `CHAINLIT_PORT` を `.env.example` から削除（[UI 機能](/current/features/ui.md)、[API 契約](/current/features/api.md)、[認証認可](/current/features/authentication.md)、[ADR-0013](/decisions/ADR-0013-mcp-gateway-per-server-streamable-http.md)）
- **Fixed**: Chainlit 2.12 の MCP persist が `status` を必須とするため、`mcp-autoload.js` の Gateway seed に `connecting` を入れ、My MCPs から `knowledge-mcp` が消える問題を直した。Gateway JWT 欠落時の `POST /mcp` は 403 にし、401 による `/login` リロードループを避ける。`POST /mcp` の Cookie 読み取りを `request.cookies` に修正し、既存 Gateway セッションの再利用と `keycloak_sub` での token store 結び直しを入れた（[UI 機能](/current/features/ui.md)、[認証認可](/current/features/authentication.md)）
- **Changed**: Gateway MCP の接続 / 実行を Chainlit 標準 MCP セッション + サーバー側 JWT 注入（`gateway_mcp_connect.py`）に統一。`/gateway-mcp` と `gateway_disabled` モデルを廃止し、プラグ UI の `POST|DELETE /mcp` と実 MCP セッションを一致させた（[UI 機能](/current/features/ui.md)、[認証認可](/current/features/authentication.md)、[ADR-0012](/decisions/ADR-0012-mcp-gateway-resource-server.md)、[ADR-0013](/decisions/ADR-0013-mcp-gateway-per-server-streamable-http.md)）
- **Changed**: Langfuse OTEL メタデータを一通り設定 — `user.id` / `session.id` / tags / metadata の `propagate_attributes`（MCP `_meta` baggage 伝播含む）、`llm.generate` を generation 型 + model / usage、`search.embed` を embedding observation + usage、ツール observation に route / server_id、環境変数 `LANGFUSE_TRACING_ENVIRONMENT` / `LANGFUSE_RELEASE`（[トレーシング](/current/features/tracing.md)、[インフラ](/current/infrastructure.md)）
- **Added**: Current-state に [Langfuse OTEL トレーシング](/current/features/tracing.md) を追加し、送信メタデータの正本を集約。`architecture.md` / `ui.md` / `api.md` / `infrastructure.md` / trace-validation Skill を cross-link で整合
- **Added**: レビュー用サブエージェント `review` を APM のプロジェクト primitive（`.apm/agents/`）として追加する。`apm install` で `.cursor/agents/` と `.claude/agents/` へ展開し、Codex は `.codex/agents/review.toml` へ変換する。CI は `scripts/check_skill_deploy.py` で Skill と合わせて一致を検証する（[インフラ](/current/infrastructure.md)）
- **Changed**: 自前 Agent Skill の正本を `.apm/skills/` にし、`apm install` で `.agents/skills/` と `.claude/skills/` へ展開する。CI は `scripts/check_skill_deploy.py` で一致を検証する（[インフラ](/current/infrastructure.md)）
- **Changed**: Chainlit と MCP Gateway のツール list/call を REST からサーバー単位 Streamable HTTP（`POST /mcp/{server_id}`）にした。発見は `GET /v1/mcp` の `{id, name, tools, url}` のまま（[API 契約](/current/features/api.md)、[認証認可](/current/features/authentication.md)、[ADR-0013](/decisions/ADR-0013-mcp-gateway-per-server-streamable-http.md)）
- **Changed**: knowledge-mcp の realm role を `mcp-reader` から `knowledge-mcp-reader` に改名した。次の Gateway MCP は別 role を Registry `required_roles` に書く（[認証認可](/current/features/authentication.md)、[ADR-0012](/decisions/ADR-0012-mcp-gateway-resource-server.md)）
- **Changed**: プラグ UI で Gateway MCP を切断すると、そのサーバーのツールを LLM / 実行から外す。再接続で戻る（[UI 機能](/current/features/ui.md)、[ADR-0012](/decisions/ADR-0012-mcp-gateway-resource-server.md)）
- **Changed**: Gateway LLM ツール名を `{server_id}__{mcp_tool_name}` にした。Token Exchange は Registry の `authentication.mode` / `resource` / `scopes` を必須とし、knowledge 向けデフォルトは使わない（[UI 機能](/current/features/ui.md)、[API 契約](/current/features/api.md)、[ADR-0012](/decisions/ADR-0012-mcp-gateway-resource-server.md)）
- **Added**: ログインから Gateway Token Exchange、knowledge-mcp 検証までの認証認可シーケンスを Current-state に記録（[認証認可](/current/features/authentication.md)）
- **Changed**: `GET /v1/mcp` は JWT の realm role が `authorization.required_roles` を満たすサーバーだけ返す（[API 契約](/current/features/api.md)、[ADR-0012](/decisions/ADR-0012-mcp-gateway-resource-server.md)）
- **Changed**: Chainlit の Gateway ツール配線を Registry / `GET /v1/mcp` ベースにした。LLM schema は knowledge 専用ハードコードではない（[UI 機能](/current/features/ui.md)、[ADR-0012](/decisions/ADR-0012-mcp-gateway-resource-server.md)）
- **Added**: MCP Gateway を導入し、Chainlit の既定 knowledge-mcp 呼び出しを Keycloak Token Exchange 経由にした。knowledge-mcp は Resource Server として JWT を検証する（[アーキテクチャ](/current/architecture.md)、[ADR-0012](/decisions/ADR-0012-mcp-gateway-resource-server.md)）
- **Fixed**: Keycloak 26 standard token exchange（V2）では `audience=knowledge-mcp` を送らず、`mcp-tools` の custom audience mapper で `aud=http://localhost:8000/mcp` を付ける。realm import が `basic` / `profile` / `email` / `roles` を消さないようにした
- **Fixed**: refresh token が無いとき Postgres の token store が `AmbiguousParameterError` になる問題（`$5::text`）
- **Added**: Cloud Agent 向けホスト CONNECT プロキシ（`.cursor/egress-proxy.py`）。ネスト Docker ではコンテナから `api.openai.com` へ直接出られない
- **Added**: Keycloak をアプリ Compose に追加し、Chainlit を OAuth ログイン必須にした（[UI 機能](/current/features/ui.md)、[インフラ](/current/infrastructure.md)、[ADR-0011](/decisions/ADR-0011-keycloak-chainlit-oauth.md)）
- **Changed**: APM 管理 Skill（`ponytail`、`test-driven-development`）を upstream 内容へ復元。リポジトリ固有ルールは `AGENTS.md` / `test-strategy` へ集約
- **Changed**: `AGENTS.md` の workflow / OKF 共通ルールを `implementation-workflow` references へ委譲し、リポジトリ固有設定に slim 化（~496行 → ~220行）
- **Changed**: `implementation-workflow` Skill を Progressive Disclosure 構成へ再編（`SKILL.md` 入口 + `references/` 8 本、`mcp-server-engineering` と同パターン）
- **Added**: Agent Skill 構成整理 — テスト方針統一（`test-strategy` 正本）、workflow 3 段階簡略化、`project-verification` Skill、`.agents` → `.claude` Skill 同期（`scripts/sync_skills.py`）、PR Release Note 要否宣言（`validate_pr_workflow.py`）、Git/PR `delivery-reference.md`
- **Added**: PR workflow CI（`src/` 変更時の Issue 紐付け、`src/` / `infra/` 変更時の Release Log 更新チェック）、`.cursor/rules/implementation-workflow.mdc`、PR テンプレート（`scripts/validate_pr_workflow.py`、`.github/workflows/pr-workflow.yml`）
- **Changed**: `mcp-server-engineering` の workflow reference を MCP 固有の `mcp-completion-checklist.md` に改名・縮小し、共通ワークフローは `implementation-workflow` Skill を正本と明記（`AGENTS.md`）
- **Added**: MCP ツール実行の output を Langfuse トレースへ記録（`record_tool_output`、`get_document` 本文は先頭 500 文字に truncate）（[API 契約](/current/features/api.md)、[インフラ](/current/infrastructure.md)）
- **Added**: DevSecOps パターンA — CI（ruff / pytest / Docker build）、`uv.lock`、Dependabot、Bandit、`uv audit`、gitleaks、Trivy、pre-commit（[インフラ](/current/infrastructure.md)、[ADR-0010](/decisions/ADR-0010-devsecops-pattern-a.md)）
- **Fixed**: Chainlit 2.12 の MCP 設定へ移行し起動を復旧。`user_servers` と静的 URL allowlist を採用し、knowledge-mcp の autoload を 2.12 形式へ合わせる（[UI 機能](/current/features/ui.md)、[ADR-0009](/decisions/ADR-0009-chainlit-mcp-user-servers-allowlist.md)）
- **Changed**: README に Langflow 任意サイドカーの番号付きクイックスタートを追加し、末尾の重複 PoC 記述を整理
- **Added**: OKF validator を拡張（YAML frontmatter、cross-link、index 整合、メタデータ検証）し、CI ワークフローとテストを追加（`scripts/validate_okf.py`、`.github/workflows/okf.yml`）
- **Changed**: `AGENTS.md` に Knowledge Catalog 連携（オプション）ガイダンスと OKF メタデータ規則を追記
- **Changed**: Release Log を Phase 6 から `## v?.?.? (未確定)` 見出し下へ追記する運用に変更。タグ確定はユーザー依頼時のみ（`implementation-workflow` Skill）
- **Changed**: OKF validator が未確定リリース見出し（先頭・最大 1 件）を許容（`scripts/validate_okf.py`）

## v1.0.0

- **Changed**: リリースログをバージョンタグ単位（前回タグからの差分）で記録する運用に変更。`implementation-workflow` Skill に `grill-me` / `grilling` による計画 refinement を追加
- **Changed**: Langflow の書き込みと Collection 確認を分離する。`Ingest.json` は書き込みのみ、類似検索は `QueryPgVector.json`（[Ingest](/current/features/ingest.md)）
- **Added**: ホスト原本（`data/ingest/`）を Langflow Files API / Flow API から順次 Ingest し、`documents` へ載せる（[Ingest](/current/features/ingest.md)、[ADR-0008](/decisions/ADR-0008-host-originals-langflow-api.md)）
- **Changed**: 同一文書の再投入を `content_hash` で検出し、未変更は Skip、変更時は親 `document_id` の旧 chunk を削除してから再 Ingest する（[検索バックエンド](/current/features/backend.md)、[Ingest](/current/features/ingest.md)、[ADR-0007](/decisions/ADR-0007-document-lifecycle.md)）
- **Changed**: `documents` を 1 行 = 1 chunk にし、Langflow Collection からシステム検索インデックスへ複製できるようにする（[検索バックエンド](/current/features/backend.md)、[Ingest](/current/features/ingest.md)、[ADR-0006](/decisions/ADR-0006-documents-chunk-schema.md)）
- **Added**: Langflow を任意サイドカーとして追加し、ファイル Ingest PoC を既存検索経路から分離する（[Ingest](/current/features/ingest.md)、[ADR-0005](/decisions/ADR-0005-langflow-ingest-sidecar.md)）
- **Fixed**: MCP `_meta` に Langfuse `langfuse_trace_id` baggage を載せ、同一トレースの FastMCP スパンが Langfuse 一覧の追加ルートにならないようにする（[インフラ](/current/infrastructure.md)、[ADR-0004](/decisions/ADR-0004-langfuse-mcp-meta-tracing.md)）
- **Changed**: Langfuse へ FastMCP と asyncpg クライアントスパンを export する（[アーキテクチャ](/current/architecture.md)、[ADR-0004](/decisions/ADR-0004-langfuse-mcp-meta-tracing.md)）
- **Added**: Chainlit 内蔵 MCP 接続 UI で Streamable HTTP / SSE サーバを追加接続でき、既定の knowledge-mcp が一覧に表示される（[UI 機能](/current/features/ui.md)、[ADR-0003](/decisions/ADR-0003-chainlit-traced-client.md)）
- **Added**: `search_knowledge` と `get_document` ツールを持つ FastMCP ベクトル検索サーバー（[API 契約](/current/features/api.md)）
- **Added**: traced FastMCP クライアント付き Chainlit チャット UI（[UI 機能](/current/features/ui.md)）
- **Added**: アプリスタック用 Docker compose とピン留め Langfuse 公式 compose（[インフラ](/current/infrastructure.md)）
- **Added**: FastMCP、pgvector、Chainlit、Langfuse `_meta` トレーシングの ADR（[意思決定](/decisions/index.md)）
- **Added**: e2e トレース伝播の自動テスト（`tests/test_trace_propagation.py`、in-memory OTel）
- **Changed**: MCP ツール input の Langfuse 記録とトレースネスト（`chat.turn` 1 本に統合、[アーキテクチャ](/current/architecture.md)）
