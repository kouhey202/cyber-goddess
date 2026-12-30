# 7つのスペース詳細仕様

共通要件：フルスタックのスペース（永続保存と agent アクションあり）をサイドバーに入れる。見た目は統一——生成り色の地、ワインレッド／ローズ系の主色、大きな角丸カード、セリフ体の大見出し、モバイル優先。各スペースは下表のアクションを必ず宣言し、agent はアクション経由で読み書きして、データベースに直接触らない。

**画像読み込みの作法（画像のあるスペースすべて）**：読み込み中は「開いています…」のプレースホルダを表示。失敗したら自動で1回再試行。それでも駄目なら「再読み込み」ボタン。最初の画面の画像を優先し、残りは遅延読み込み。15秒応答がなければアドレスを変えて再試行（最大2回）し、それでも駄目なら再読み込みボタンを出す。原因と調べ方は [troubleshooting.md](troubleshooting.md) 参照。

## 1. キャラクターパネル

機能：都市＋日付／曜日＋リアルタイム時計。キャラクター名／年齢／立場。状態フィールド（位置／気分／今の活動／表情／服装／参照画像）。「今の状態を同期」と「状態を変える」。自分から連絡の設定（強さスライダー 0〜100 と段階の文言、スイッチ、時間帯、音声／自撮り／日常／甘えの4スイッチ、特別な頼みごとの入力、「今すぐ1回連絡して」）。状態足跡のタイムライン。関連記憶の一覧（編集／削除可能）。

データモデル：character_state（1行）、proactive_settings（1行）、footprints、memories、requests（同期／自分から連絡の起動リクエストキュー）。

| アクション | 用途 |
|---|---|
| get_state | 全状態、自分から連絡の設定、特別な頼みごと、未処理リクエストを読む |
| update_state | 都市／位置／気分／活動／表情／服装を更新。デフォルトで足跡も記録 |
| get_proactive_settings | 自分から連絡の設定（スイッチ／強さ／時間帯／4スイッチ／特別な頼みごと）を読む |
| update_proactive_settings | 自分から連絡の設定を更新。未入力フィールドは不変 |
| append_footprint | 足跡タイムラインに1件追加。未入力フィールドは今の状態を引き継ぐ |
| list_footprints / delete_footprint | 足跡の一覧／削除 |
| list_memories / upsert_memory / delete_memory | 関連記憶の追加・変更・削除・取得 |
| upload_reference / delete_reference | 参照画像のアップロード差し替え／削除 |
| request_sync | 「今の状態を同期」リクエストを記録して agent に処理させる |
| request_proactive_now | 「今すぐ1回連絡して」リクエストを記録 |
| clear_requests | agent が処理後に未処理リクエストを消す |

## 2. ストーリースペース

機能：ストーリー分岐の設定一覧（名前／場所／タグ／設定内容）、分岐の新規作成、「小雲に1本考えてもらう」、ヒントタグ、検索、分岐を開く／閉じる。開いている分岐は会話と自分からの連絡に注入される。

データモデル：storylines、storyline_requests。

| アクション | 用途 |
|---|---|
| list_storylines | 全分岐を一覧（開いているものが先） |
| create_storyline | 分岐設定を新規作成 |
| update_storyline / delete_storyline | 分岐の編集／削除 |
| activate_storyline | 1本を開いて現在に設定（他は自動で閉じる）。null を渡すと閉じて日常に戻る |
| get_active_storyline | 今開いている分岐を読む（なければ null） |
| request_storyline / get_requests / clear_requests | 「考えてもらう」リクエストキュー |

## 3. 声

機能：今の固定声カード、試聴台（試聴テキスト＋感情の指示）、声の一覧、パラメータ（model／speed／感情のデフォルト／指示文のデフォルト、永続化）、設定状態（未設定／設定済み）。未設定のとき試聴はリクエストを記録するだけで、再生を偽らない。

データモデル：voice_config（1行）、voices、voice_requests。

| アクション | 用途 |
|---|---|
| get_voice_config | 今の固定声、Irodori-TTS パラメータ、感情、設定状態を読む |
| update_voice_config | パラメータ／感情／試聴テキストを更新（変えるフィールドだけ渡す） |
| list_voices / upsert_voice / delete_voice | 声一覧の追加・変更・削除・取得（声ファイル .voice.gguf の場所を含む） |
| set_current_voice | 今の固定声を設定 |
| set_integration_status | connected / pending を表示（実際に設定できてからだけ connected にできる） |
| request_preview / get_requests / clear_requests | 試聴リクエストキュー |

注意：声の設定は本人だけが読み書きできる場合がある。agent がサブタスクの文脈でデフォルトの読み取り専用ビュー（未設定、デフォルトパラメータ）を読んでも、設定が失われたとは判断せず、メインの文脈で再確認する。

## 4. アルバム

機能：表紙、検索、複数選択、写真／動画のアップロード、並び替え（新しい順）、分類（全部／お気に入り／日常／外出／仕事、拡張可能）、お気に入り、メモ、大きな画像表示。

データモデル：photos（画像 blob＋メモ／分類／お気に入り）、categories。

| アクション | 用途 |
|---|---|
| add_photo | 写真／動画を収める（base64＋mimeType か url、メモ／分類／お気に入り付き） |
| list_photos | 分類／キーワードで絞って一覧。分類ごとの件数と統計を含む |
| get_stats | 総枚数／お気に入り数／最新1枚／分類ごとの件数 |
| toggle_favorite | お気に入りの付け外し |
| update_photo / delete_photo | メモ・分類の変更／削除（ファイルも一緒に削除） |
| delete_photos / update_photos_category | 一括削除／一括で分類変更 |
| add_category | 分類を追加 |

## 5. 衣装棚

機能：今着ている服のカード、絞り込み（全部／お気に入り／主人が褒めた）、衣装の追加、今着ているに設定、お気に入り、主人が褒めた印、各衣装の写真。

データモデル：outfits（名前／説明／分類／メモ／画像／今着ている／お気に入り／褒められた）。

| アクション | 用途 |
|---|---|
| list_outfits | 全衣装を印付きで一覧 |
| get_current_outfit | 今着ている衣装を取る（なければ null） |
| add_outfit | 新しい衣装を収める。画像付きも可 |
| update_outfit / delete_outfit | 編集／削除（画像を含む） |
| set_current_outfit | 今着ているに設定（他は自動で外れる） |
| toggle_favorite / mark_praised | お気に入り／主人が褒めた印 |

## 6. シーン

機能：今のシーンのカード、シーンの追加、絞り込み（全部／お気に入り／家／オフィス／外出）、検索、お気に入り、各シーンの雰囲気画像＋完全な説明。

データモデル：scenes（名前／分類／雰囲気の説明／画像／今のシーン／お気に入り）。

| アクション | 用途 |
|---|---|
| list_scenes | 分類／お気に入り／キーワードで一覧。今のシーンの印を含む |
| get_current_scene | 今のシーンを取る（なければ null） |
| add_scene | シーンを追加。説明と画像付きも可、今のシーン／お気に入りに直接設定も可 |
| update_scene / delete_scene | 編集（画像差し替え／削除を含む）／削除 |
| set_current_scene | 今のシーンに設定（他は自動で外れる） |
| toggle_favorite | お気に入りの印 |

## 7. バックアップパネル

機能：毎晩自動バックアップのスイッチ、次回バックアップまでのカウントダウン、最近のバックアップの日付／サイズ、「今すぐバックアップ」、「同期確認」、保持数／合計サイズ／直近7日の統計、バックアップ履歴、Drive 接続状態（未接続／接続済み）。

データモデル：backup_settings（1行）、backups、backup_requests。

| アクション | 用途 |
|---|---|
| get_backup_status | スイッチ、接続状態、次回実行、最近のバックアップ、統計、未処理リクエスト数を読む |
| update_backup_settings | 毎晩自動バックアップのスイッチ |
| set_integration_status | Drive の not_connected / connected / error を表示（実際に認可されてからだけ connected にできる） |
| record_backup | 実際のバックアップ完了後に記録（日付／サイズ／場所／状態）。履歴行はこれでだけ生まれる |
| list_backups | バックアップ履歴を一覧（新しい順） |
| create_backup_request / get_requests / clear_requests | パネルボタンのリクエストキュー（今すぐバックアップ／同期確認） |

サイズ表示は正確なバイト数から整形して統一し、ラベルと合計が食い違わないようにする。パネルが開いている間は毎分自動更新する。
