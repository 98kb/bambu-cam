# Release Bambu Cam

The README and the website link to `releases/latest/download/<file>`. Those links work only when the newest release is a **normal** release and holds these files under these exact names:

- `bambu-cam-setup.exe`
- `bambu-cam_amd64.deb`
- `Packages` and `InRelease`: they make the release an apt repository. Without them, `apt update` fails for all Linux users.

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
$SRC/packaging/linux/apt-repo.sh $OUT    # signs; the owner enters the passphrase
```

`apt-repo.sh` signs with the private key of `docs/bambu-cam.gpg`, which only the owner has. Never replace that key to get past an error: installed systems accept only the key they have.

Done when the run succeeded with `headSha` equal to `$C`, `dpkg-deb -f $OUT/bambu-cam_amd64.deb Version` prints `$V`, and `$OUT` holds the four files.

## 2. Make a draft

Start from the notes of the previous release (`gh release view --json body -q .body`). Update what is new, the version, the list of what is not tested, and the SHA-256 block.

```sh
gh release create v$V --draft --target $C --title "Bambu Cam $V beta" --notes-file notes.md $OUT/*
```

The title ends with "beta", because Bambu Cam is beta software. The word is only in the title: the release stays a normal release, not a pre-release.

Done when the draft has the four files, and the digests of the installer and the package equal the SHA-256 block. Show the draft to the owner, together with the pictures of the app from Windows Server: the artifact `app-pictures` of the run in step 1. If nobody tested on Windows 10 and 11, the notes say so.

## 3. Publish when the owner says so

```sh
git tag -a v$V -m "Bambu Cam $V" $C && git push origin v$V
gh release edit v$V --draft=false --prerelease=false --latest
```

GitHub ignores a pre-release for `latest`. Put untested parts in the notes instead.

A pull request that changes the website or the README for this version waits until now, because a merge to `main` publishes it. Ask the owner to merge it as soon as the release is public.

## 4. Check the public links

```sh
cd $(mktemp -d)
for f in bambu-cam-setup.exe bambu-cam_amd64.deb; do
  curl -fsSLO https://github.com/98kb/bambu-cam/releases/latest/download/$f &
done; wait
gh release view v$V -R 98kb/bambu-cam --json body -q .body | grep -E '^[0-9a-f]{64}  ' | sha256sum -c
for f in InRelease Packages; do curl -fsSLO https://github.com/98kb/bambu-cam/releases/latest/download/$f; done
curl -fsSLO https://bambu-cam.98kb.dev/bambu-cam.gpg
gpgv --keyring ./bambu-cam.gpg InRelease && grep -q "$(sha256sum < Packages | cut -d' ' -f1)" InRelease && grep "$(sha256sum < bambu-cam_amd64.deb | cut -d' ' -f1)" Packages
```

Done when both files print `OK`, `gpgv` prints `Good signature`, and the last command prints a `SHA256` line. If one fails, the download is broken for users now: upload the correct file with `gh release upload v$V <file> --clobber`, and check again.

The links need no change. The file sizes in MB are in these places. Update them when a size changes:

- the installer: both **Download for Windows** buttons in `docs/index.html`;
- the package: the steps for Debian and Ubuntu in `docs/index.html`;
- the installer: `.github/readme/windows.png`. Change `SAYS` in `internal/prototypes/2026-12-25-design-system-overhaul/site.js`, open `website.html?button&system=windows` there over HTTP, and save a picture of the button at double size.
