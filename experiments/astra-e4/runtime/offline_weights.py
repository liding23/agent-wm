"""Use already-installed, revision-pinned Hugging Face snapshots."""
from argparse import ArgumentParser
from huggingface_hub import hf_hub_download, snapshot_download
from cosmos_predict2._src.imaginaire.utils import checkpoint_db

def install():
    def resolve(args):
        parser=ArgumentParser()
        parser.add_argument('repo')
        parser.add_argument('file', nargs='?')
        parser.add_argument('--revision', required=True)
        parser.add_argument('--repo-type', choices=['model'], required=True)
        parser.add_argument('--include', nargs='+', action='append')
        parser.add_argument('--exclude', nargs='+', action='append')
        req=parser.parse_intermixed_args(args)
        common=dict(repo_id=req.repo, revision=req.revision, local_files_only=True)
        return hf_hub_download(filename=req.file, **common) if req.file else snapshot_download(**common)
    checkpoint_db._hf_download=resolve
