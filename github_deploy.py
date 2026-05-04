"""
FinSage — GitHub Deployment Module
Autonomously creates GitHub repos and pushes all source files using PyGithub.
"""
import os
from typing import Dict, Optional


def deploy_to_github(
    repo_name: str,
    files_dict: Dict[str, str],
    github_token: Optional[str] = None,
    private: bool = False,
    description: str = "FinSage — AI Financial Advisor for Indian Markets",
) -> Dict[str, str]:
    """
    Create a GitHub repository and push all files.

    Args:
        repo_name: Name for the new repository
        files_dict: Dict mapping file paths to file contents
        github_token: GitHub Personal Access Token (falls back to env var)
        private: Whether the repo should be private
        description: Repository description

    Returns:
        Dict with status, repo_url, and message
    """
    token = github_token or os.environ.get("GITHUB_TOKEN")
    if not token:
        return {
            "status": "error",
            "message": "GitHub token not found. Set GITHUB_TOKEN env var or pass it directly.",
            "repo_url": None,
        }

    try:
        from github import Github, GithubException, Auth

        auth = Auth.Token(token)
        g = Github(auth=auth)
        user = g.get_user()

        # Check if repo already exists
        try:
            existing = user.get_repo(repo_name)
            return {
                "status": "error",
                "message": f"Repository '{repo_name}' already exists at {existing.html_url}. Choose a different name or delete the existing repo.",
                "repo_url": existing.html_url,
            }
        except Exception:
            pass  # Repo doesn't exist, good to create

        # Create repository
        repo = user.create_repo(
            name=repo_name,
            description=description,
            private=private,
            auto_init=False,
        )

        # Push files one by one via the Contents API
        first_file = True
        for file_path, content in files_dict.items():
            try:
                if first_file:
                    repo.create_file(
                        path=file_path,
                        message=f"Add {file_path}",
                        content=content,
                        branch="main",
                    )
                    first_file = False
                else:
                    repo.create_file(
                        path=file_path,
                        message=f"Add {file_path}",
                        content=content,
                        branch="main",
                    )
            except GithubException as e:
                if e.status == 422:  # File already exists
                    contents = repo.get_contents(file_path, ref="main")
                    repo.update_file(
                        path=file_path,
                        message=f"Update {file_path}",
                        content=content,
                        sha=contents.sha,
                        branch="main",
                    )
                else:
                    raise

        g.close()

        return {
            "status": "success",
            "message": f"Successfully deployed {len(files_dict)} files to GitHub!",
            "repo_url": repo.html_url,
        }

    except ImportError:
        return {
            "status": "error",
            "message": "PyGithub is not installed. Run: pip install PyGithub",
            "repo_url": None,
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Deployment failed: {str(e)}",
            "repo_url": None,
        }


def gather_source_files(project_dir: str = ".") -> Dict[str, str]:
    """
    Gather all FinSage source files for deployment.

    Args:
        project_dir: Path to the project directory

    Returns:
        Dict mapping file paths to their contents
    """
    target_files = [
        "agent.py",
        "fund_tools.py",
        "market_tools.py",
        "calculator.py",
        "github_deploy.py",
        "app.py",
        "cli.py",
        "requirements.txt",
        "README.md",
        ".env.example",
    ]

    files_dict = {}
    for fname in target_files:
        fpath = os.path.join(project_dir, fname)
        if os.path.exists(fpath):
            with open(fpath, "r", encoding="utf-8") as f:
                files_dict[fname] = f.read()

    return files_dict
