#!/usr/bin/env python3
import argparse
import os
import sys
import shutil
from typing import Optional


def _ensure_boto3(profile: Optional[str]):
    try:
        import boto3  # noqa: F401
    except Exception as exc:
        print("boto3 の読み込みに失敗しました。'pip install -r requirements.txt' を実行してください", file=sys.stderr)
        raise
    if profile:
        import boto3
        import botocore
        try:
            boto3.setup_default_session(profile_name=profile)
        except botocore.exceptions.ProfileNotFound:
            print(f"指定された AWS プロファイルが見つかりません: {profile}", file=sys.stderr)
            raise


def _fetch_ami_from_ssm(parameter_name: str, region: Optional[str]) -> str:
    import boto3
    client = boto3.client("ssm", region_name=region)
    resp = client.get_parameter(Name=parameter_name)
    return resp["Parameter"]["Value"]


def _load_yaml_preserve(filepath: str):
    try:
        from ruamel.yaml import YAML
    except Exception:
        print("ruamel.yaml の読み込みに失敗しました。'pip install -r requirements.txt' を実行してください", file=sys.stderr)
        raise
    yaml = YAML()
    yaml.preserve_quotes = True
    yaml.indent(sequence=2, offset=2)
    with open(filepath, "r", encoding="utf-8") as f:
        data = yaml.load(f)
    return yaml, data


def _dump_yaml_preserve(yaml, data, filepath: str):
    with open(filepath, "w", encoding="utf-8") as f:
        yaml.dump(data, f)


def _detect_default_paths(repo_root: str):
    # 本リポジトリのサンプル構成に基づくデフォルト
    product_root = os.path.join(
        repo_root,
        "templates",
        "iovpf",
        "Portfolios",
        "workload",
        "Products",
        "data-collection-middleware",
    )
    source_version = "v1"
    return product_root, source_version


def update_image_id(
    repo_root: str,
    product_root: Optional[str],
    source_version: Optional[str],
    new_version: Optional[str],
    image_id: Optional[str],
    ssm_parameter_name: Optional[str],
    region: Optional[str],
    profile: Optional[str],
    dry_run: bool,
):
    if not product_root or not source_version:
        default_root, default_src = _detect_default_paths(repo_root)
        product_root = product_root or default_root
        source_version = source_version or default_src

    source_dir = os.path.join(product_root, "Versions", source_version)
    source_template = os.path.join(source_dir, "product.template.yaml")

    if not os.path.exists(source_template):
        raise FileNotFoundError(f"テンプレートが見つかりません: {source_template}")

    target_dir = source_dir
    if new_version:
        target_dir = os.path.join(product_root, "Versions", new_version)
        if os.path.exists(target_dir):
            raise FileExistsError(f"新バージョンのディレクトリが既に存在します: {target_dir}")
        if dry_run:
            print(f"[DRY-RUN] コピー {source_dir} -> {target_dir}")
        else:
            shutil.copytree(source_dir, target_dir)

    target_template = os.path.join(target_dir, "product.template.yaml")

    if not image_id and not ssm_parameter_name:
        raise ValueError("--image-id または --ssm-parameter-name のいずれかは必須です")

    if ssm_parameter_name:
        _ensure_boto3(profile)
        image_id = _fetch_ami_from_ssm(ssm_parameter_name, region)

    yaml, data = _load_yaml_preserve(target_template)

    if "Parameters" not in data or data["Parameters"] is None:
        data["Parameters"] = {}
    parameters = data["Parameters"]

    if "ImageID" not in parameters or parameters["ImageID"] is None:
        parameters["ImageID"] = {}

    before = parameters["ImageID"].get("Default")
    parameters["ImageID"]["Type"] = parameters["ImageID"].get("Type", "String")
    parameters["ImageID"]["Description"] = parameters["ImageID"].get(
        "Description", "AMI ID used for EC2 instance"
    )
    parameters["ImageID"]["Default"] = image_id

    if dry_run:
        print(f"[DRY-RUN] 更新対象: {target_template}")
        print(f"[DRY-RUN] ImageID.Default: {before} -> {image_id}")
    else:
        _dump_yaml_preserve(yaml, data, target_template)
        print(f"更新しました: {target_template}")
        print(f"ImageID.Default: {before} -> {image_id}")


def main():
    parser = argparse.ArgumentParser(
        description="ServiceCatalogFactory のプロダクトテンプレートの ImageID(Default) を更新します。"
    )
    parser.add_argument(
        "--repo-root",
        default=os.path.abspath(os.path.dirname(os.path.dirname(__file__))),
        help="リポジトリのルートディレクトリ (デフォルト: このスクリプトの親ディレクトリ)",
    )
    parser.add_argument(
        "--product-root",
        default=None,
        help="プロダクトのルート (templates/.../Products/<product>)。省略時はサンプル構成を推測",
    )
    parser.add_argument(
        "--source-version",
        default=None,
        help="コピー元バージョン (例: v1)。省略時は v1 を使用",
    )
    parser.add_argument(
        "--new-version",
        default=None,
        help="新しく作成するバージョン名 (例: v2)。指定時は source をコピーして作成",
    )
    parser.add_argument(
        "--image-id",
        default=None,
        help="直接指定する AMI ID (例: ami-0123456789abcdef0)",
    )
    parser.add_argument(
        "--ssm-parameter-name",
        default=None,
        help="AMI ID を取得する SSM パラメータ名",
    )
    parser.add_argument(
        "--region",
        default=None,
        help="SSM 参照に使用する AWS リージョン (例: ap-northeast-1)",
    )
    parser.add_argument(
        "--profile",
        default=None,
        help="AWS CLI プロファイル名",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="実ファイルを更新せず、変更内容のみ表示",
    )

    args = parser.parse_args()

    try:
        update_image_id(
            repo_root=os.path.abspath(args.repo_root),
            product_root=args.product_root,
            source_version=args.source_version,
            new_version=args.new_version,
            image_id=args.image_id,
            ssm_parameter_name=args.ssm_parameter_name,
            region=args.region,
            profile=args.profile,
            dry_run=args.dry_run,
        )
    except Exception as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()


