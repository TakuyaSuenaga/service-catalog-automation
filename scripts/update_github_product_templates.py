#!/usr/bin/env python3
import argparse
import base64
import os
import re
import sys
from typing import List, Optional, Tuple


def _ensure_deps():
    try:
        import github  # noqa: F401
    except Exception:
        print("必要な依存がありません。'pip install -r requirements.txt' を実行してください", file=sys.stderr)
        raise


def _replace_image_id_in_text(
    text: str,
    ami_name: str,
    ami_id: str,
) -> Tuple[str, bool, Optional[str]]:
    # 固定フォーマット:
    #   <indent>(ImageId|ImageID)-<ami_name>:
    #   <indent>  Type: ...
    #   <indent>  Description: ...
    #   <indent>  Default: <value> [# comment]

    key_pattern = rf"(?m)(^\s*(?:ImageId|ImageID)-{re.escape(ami_name)}:\n\s*Type:.*\n\s*Description:.*\n\s*Default:\s*)(\S+)"

    m = re.search(key_pattern, text)
    if not m:
        return text, False, None

    before_value = m.group(2)
    if before_value == ami_id:
        return text, False, before_value

    new_text = re.sub(key_pattern, rf"\g<1>{ami_id}", text, count=1)
    return new_text, True, before_value


def find_product_template_paths(repo, base_path: str = "") -> List[str]:
    # すべての product.template.yaml を列挙
    paths: List[str] = []
    contents = repo.get_contents(base_path or "/")
    stack = contents if isinstance(contents, list) else [contents]
    while stack:
        item = stack.pop(0)
        if item.type == "dir":
            stack.extend(repo.get_contents(item.path))
        else:
            if item.name == "product.template.yaml":
                paths.append(item.path)
    return paths


def update_files(
    repo,
    file_paths: List[str],
    ami_name: str,
    ami_id: str,
    branch: str,
):
    updated = []
    for path in file_paths:
        file = repo.get_contents(path, ref=branch)
        content = base64.b64decode(file.content).decode("utf-8")
        # テキスト置換で更新
        new_text, changed, before = _replace_image_id_in_text(content, ami_name, ami_id)
        if not changed:
            continue
        key = f"ImageID-{ami_name}"
        commit_msg = f"chore: update {key}.Default to {ami_id} in {path}"
        repo.update_file(
            path,
            commit_msg,
            new_text,
            file.sha,
            branch=branch,
        )
        updated.append((path, before, ami_id))
    return updated


def main():
    _ensure_deps()
    from github import Github

    parser = argparse.ArgumentParser(description="GitHub リポジトリ内の product.template.yaml を一括更新")
    parser.add_argument("--token", required=True, help="GitHub Token")
    parser.add_argument("--repo", required=True, help="オーナー/リポジトリ (例: user/repo)")
    parser.add_argument("--base-branch", default="develop", help="ベースブランチ名")
    parser.add_argument("--work-branch", required=True, help="作成する作業ブランチ名")
    parser.add_argument("--ami-name", required=True, help="AMI 名 (例: data-collection-middleware)")
    parser.add_argument("--ami-id", required=True, help="AMI ID (例: ami-xxxxxxxxxxxxxxxxx)")

    args = parser.parse_args()

    gh = Github(args.token)
    repo = gh.get_repo(args.repo)

    # 作業ブランチを作成（存在しない場合のみ）
    base_ref = repo.get_git_ref(f"heads/{args.base_branch}")
    try:
        repo.get_git_ref(f"heads/{args.work_branch}")
    except Exception:
        repo.create_git_ref(ref=f"refs/heads/{args.work_branch}", sha=base_ref.object.sha)

    paths = find_product_template_paths(repo)
    updated = update_files(repo, paths, args.ami_name, args.ami_id, branch=args.work_branch)

    if not updated:
        print("変更はありませんでした。")
        return 0

    print("更新ファイル:")
    for path, before, after in updated:
        print(f"- {path}: {before} -> {after}")
    return 0


if __name__ == "__main__":
    sys.exit(main())


