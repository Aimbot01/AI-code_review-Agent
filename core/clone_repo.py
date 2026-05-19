from git import Repo
import os
import shutil
import stat

def remove_readonly(func, path, excinfo):
    # Clear the read-only bit and retry the removal
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except Exception:
        pass

def clone_repository(repo_url):
    repo_path = "repos/temp_repo"

    if os.path.exists(repo_path):
        shutil.rmtree(repo_path, onerror=remove_readonly)

    Repo.clone_from(repo_url, repo_path)

    return repo_path