# Release Bambu Cam

The README and the website link to `releases/latest/download/<file>`. Those links work only when the newest release is a **normal** release and holds both files under these exact names:

- `bambu-cam-setup.exe`
- `bambu-cam_amd64.deb`

The builds write these names. The version is inside the files, in the tag and in the release title.

## 1. Build both files from one commit

Build from `origin/main`, not from the working folder: another session can have a different branch checked out there.

```sh
V=x.y.z
git fetch origin && C=$(git rev-parse origin/main)
OUT=$(mktemp -d) SRC=$(mktemp -d)
gh workflow run windows.yml --ref main -f version=$V    # prints the run URL
git archive $C | tar x -C $SRC && (cd $SRC && VERSION=$V ./build-deb.sh) && cp $SRC/dist/bambu-cam_amd64.deb $OUT/
gh run download <run-id> -n bambu-cam-$V-windows -D $OUT    # after the run succeeds
```

Done when the run succeeded with `headSha` equal to `$C`, `dpkg-deb -f $OUT/bambu-cam_amd64.deb Version` prints `$V`, and `$OUT` holds both files.

## 2. Make a draft

Start from the notes of the previous release (`gh release view --json body -q .body`). Update what is new, the version, the list of what is not tested, and the SHA-256 block.

```sh
gh release create v$V --draft --target $C --title "Bambu Cam $V" --notes-file notes.md $OUT/*
```

Done when the draft has both files and their digests equal the SHA-256 block. Show the draft to the owner.

## 3. Publish when the owner says so

```sh
git tag -a v$V -m "Bambu Cam $V" $C && git push origin v$V
gh release edit v$V --draft=false --prerelease=false --latest
```

GitHub ignores a pre-release for `latest`. Put untested parts in the notes instead.

## 4. Check the public links

```sh
cd $(mktemp -d)
for f in bambu-cam-setup.exe bambu-cam_amd64.deb; do
  curl -fsSLO https://github.com/98kb/bambu-cam/releases/latest/download/$f &
done; wait
gh release view v$V -R 98kb/bambu-cam --json body -q .body | grep -E '^[0-9a-f]{64}  ' | sha256sum -c
```

Done when both files print `OK`. If one fails, the download is broken for users now: upload the correct file with `gh release upload v$V <file> --clobber`, and check again.

The links need no change. The download buttons show the file sizes in MB, in `docs/index.html` and in the images in `.github/readme/`. Update them when a size changes.
