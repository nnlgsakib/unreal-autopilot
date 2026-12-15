"""Make an Unreal project ready for Git: .gitignore for generated folders, .gitattributes that put binary assets in
Git LFS and make them lockable (two people cannot edit one .uasset at once; they cannot be merged).

python git_setup.py PROJECT_FOLDER [--init]

Never overwrites: an existing .gitignore or .gitattributes is left alone and reported. --init also runs `git init` and
`git lfs install --local` when the folder is not a repository yet. Ask the user before --init. Locking needs a server
with LFS locks (GitHub, GitLab, Gitea): `git lfs lock Content/Maps/Main.umap` before editing, `git lfs unlock` after.
Teams with many artists and big binaries often use Perforce instead; Unreal's Revision Control menu supports both.
"""
import argparse
import pathlib
import subprocess
import sys

IGNORE = """# Unreal: generated, rebuilt on open
Binaries/
DerivedDataCache/
Intermediate/
Saved/
Build/
.vs/
.idea/
*.sln
*.suo
*.VC.db
*.opensdf
*.sdf
Plugins/*/Binaries/
Plugins/*/Intermediate/
# local only
*.log
"""
BINARY = ["uasset", "umap", "ubulk", "uexp", "upk", "png", "jpg", "jpeg", "tga", "exr", "hdr", "psd", "tif", "tiff", "fbx",
          "obj", "glb", "gltf", "abc", "usd", "usdz", "wav", "mp3", "ogg", "mp4", "mov", "ttf", "otf", "bin", "dll", "exe", "pdb", "zip"]
ATTRS = "# Unreal assets in Git LFS; .uasset and .umap cannot be merged, so they are lockable\n" + "".join(
    "*.%s filter=lfs diff=lfs merge=lfs -text%s\n" % (e, " lockable" if e in ("uasset", "umap") else "") for e in BINARY)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--init", action="store_true")
    a = ap.parse_args()
    root = pathlib.Path(a.project).resolve()
    if not list(root.glob("*.uproject")):
        sys.exit("no .uproject in %s" % root)
    for name, text in ((".gitignore", IGNORE), (".gitattributes", ATTRS)):
        f = root / name
        if f.exists():
            print("kept existing", f)
        else:
            f.write_text(text, encoding="utf-8", newline="\n")
            print("wrote", f)
    if a.init and not (root / ".git").exists():
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        r = subprocess.run(["git", "lfs", "install", "--local"], cwd=root, capture_output=True, text=True)
        print("git init done;", "LFS on" if r.returncode == 0 else "Git LFS is not installed: get it from git-lfs.com, then run git lfs install --local")


if __name__ == "__main__":
    main()
