# service-catalog-automation

これは AWS Service Catalog Factory を使ってポートフォリオ/プロダクトの IaC を管理するためのサンプル構成です。

## ローカル更新ツール

AMI 更新に合わせてプロダクトテンプレート (`product.template.yaml`) の `Parameters.ImageID.Default` を書き換えるスクリプトを同梱しています。

### 事前準備

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

### 使い方

基本 (直接 AMI ID 指定):

```bash
python scripts/update_product_template.py \
  --image-id ami-0123456789abcdef0
```

SSM パラメータから取得:

```bash
python scripts/update_product_template.py \
  --ssm-parameter-name /ami/workbench/latest \
  --region ap-northeast-1 \
  --profile default
```

新バージョンを作成して更新 (例: v1 をコピーして v2 を作成・更新):

```bash
python scripts/update_product_template.py \
  --ssm-parameter-name /ami/workbench/latest \
  --region ap-northeast-1 \
  --new-version v2
```

テンプレートの場所を明示的に指定したい場合:

```bash
python scripts/update_product_template.py \
  --product-root templates/iovpf/Portfolios/workload/Products/data-collection-middleware \
  --source-version v1 \
  --image-id ami-0abc...
```

Dry-run (変更を適用せず表示のみ):

```bash
python scripts/update_product_template.py --ssm-parameter-name /ami/workbench/latest --dry-run
```

出力例:

```
[DRY-RUN] 更新対象: templates/iovpf/Portfolios/workload/Products/data-collection-middleware/Versions/v1/product.template.yaml
[DRY-RUN] ImageID.Default: ami-old -> ami-new
```
