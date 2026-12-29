# Verify a signed release

Starting with [0.7.0](https://github.com/FrankOnXY/runcat-runner-kit/releases/tag/v0.7.0), the [release job](../.github/workflows/release.yml) signs the Python source distribution (`runcat_runner_kit-0.7.0.tar.gz`), wheel, sample ZIPs, artwork, tutorial and inventory files. Use the named assets attached by the project. GitHub's automatically generated “Source code” archives and the Git tag itself are outside this signature. Earlier releases have checksums only.

## Verify before installation

Install a current [GitHub CLI](https://cli.github.com/) from a trusted source, authenticate for read access and use an empty directory. Confirm the intended version and full commit against the reviewed main-branch change before proceeding. The example below expects a lightweight release tag. A missing attestation, unexpected identity or mismatch is a reason to stop.

```sh
set -eu
repo=FrankOnXY/runcat-runner-kit
tag=v0.7.0
commit=$(gh api "repos/$repo/git/ref/tags/$tag" --jq '.object.sha')
printf 'Release commit %s\n' "$commit"
mkdir downloads
gh release download "$tag" --repo "$repo" --dir downloads
for file in downloads/*; do
  gh attestation verify "$file" --repo "$repo" \
    --signer-workflow "$repo/.github/workflows/release.yml" \
    --source-ref "refs/tags/$tag" --source-digest "$commit" \
    --deny-self-hosted-runners
done
```

Once all signatures pass, a trusted installation of Runner Kit can check the complete directory with `runnerkit verify-release downloads --version 0.7.0 --commit "$commit"`. The release manifest describes the exact asset set.

## Public keys and identity

The hosted Actions runner generates a short-lived signing key during the tag job. The private key is ephemeral and is never uploaded to the release site. GitHub's OIDC identity binds the workflow to a signing certificate from the public Sigstore service. Each signed statement binds the subject digests to the workflow and revision. Look up [project attestations](https://github.com/FrankOnXY/runcat-runner-kit/attestations) and the [Sigstore transparency log](https://search.sigstore.dev/).

The certificate in the attestation bundle supplies the public verification key. The CLI validates the certificate and log proof against trusted Sigstore roots. Use `gh attestation download FILE --repo "$repo"` to save a bundle and `gh attestation trusted-root` to obtain the current public roots from a trusted machine. Follow the [GitHub CLI verification reference](https://cli.github.com/manual/gh_attestation_verify) for offline verification. The check verifies origin and integrity. Review the code and release notes before relying on a build.

Report unexpected verification failures through the [security policy](../SECURITY.md). Do not install an artifact from a failed check.
