# os-release fixtures

Verbatim `/etc/os-release` files (issue #49), used by `tests/test_os_release_fixtures.py`.
File names are `<os-release ID>-<VERSION_ID>`, or just the ID for rolling releases.

## Official container images

Copied on 2026-12-06 with `docker create --platform linux/amd64 <image>` and
`docker cp -L <container>:/etc/os-release` (the image digest pins the exact image).

| Fixture | Image | Digest |
|---|---|---|
| `almalinux-8.10` | `almalinux:8.10` | `sha256:768bedc30fe0a536adb0a65d2eddb7caad364e514fbddd0ae9e026975f590342` |
| `almalinux-9.5` | `almalinux:9.5` | `sha256:e9bc8f598ddfe585b2bcf6402e1f4dae7eb689c8c9361877fcdd1efc86c18799` |
| `alpine-3.20` | `alpine:3.20` | `sha256:d9e853e87e55526f6b2917df91a2115c36dd7c696a35be12163d44e6e2a4b6bc` |
| `alpine-3.21` | `alpine:3.21` | `sha256:bc21487101ae47172509130ee1092cc273a831968d64b617776d1f69c81e42ab` |
| `amzn-2` | `amazonlinux:2` | `sha256:bd5f27d2bb8c3d27812a04d138e17721ab2d1bc714472d00afbb3658ca3346ee` |
| `amzn-2023` | `amazonlinux:2023` | `sha256:3d8551cc614021b91b8079a8924cc32b8e95c556da686740db2ac38dec438987` |
| `arch` | `archlinux:base` | `sha256:2c5ac1ad1892a11f26b77c0de62d15556ab4b11e97c166db9706f13e35ab77a7` |
| `centos-stream-9` | `quay.io/centos/centos:stream9` | `sha256:11518b98d8191980149b4dbcfa32a58d220e2aae07837cc8e4186be19cb0c0d2` |
| `centos-stream-10` | `quay.io/centos/centos:stream10` | `sha256:abf577fce5826c48210096f341287db694188426dcc0f8b68a02d0d96b936d33` |
| `clear-linux-os` | `clearlinux:latest` | `sha256:ea82c1042e56f70b697844a9060d49c87bf4193c5cb9a2f34c45ee3e756019f7` |
| `debian-12` | `debian:12` | `sha256:1d04200c2ece1d4d75a2a6f8e11ebce7d86a2ae28b34bb2c9cbb3ee9f4953e75` |
| `devuan-5` | `devuan/devuan:daedalus` | `sha256:5813012f2898772c3cc766dec17eafa5a7afe9318fe7e2fcbf7bfde3b500345d` |
| `elementary-7` | `elementary/docker:stable` | `sha256:182238768d9074d31e7abce204641c9549190e5cf39d7c1e917c2fb657b33ca5` |
| `fedora-41` | `fedora:41` | `sha256:f1a3fab47bcb3c3ddf3135d5ee7ba8b7b25f2e809a47440936212a3a50957f3d` |
| `gentoo` | `gentoo/stage3:latest` | `sha256:249a0bdf2864e99957855ef84d96671bfc66dcc30de0f338164bff7a86a2ad52` |
| `kali-2026.4` | `kalilinux/kali-rolling:latest` | `sha256:007d88a0c53beea522372fcb259cf07e2134e1fbeb10ac5dcfdaf2b56a3ee8cd` |
| `linuxmint-21.3` | `linuxmintd/mint21.3-amd64:latest` | `sha256:c21780951eb8b1a626078d06e761047d21b3479aa242c11569e141581f012d11` |
| `manjaro` | `manjarolinux/base:latest` | `sha256:bbf1f1d746f28e138eea610e140d2f28cbb5b7c5da2fbff034b883527aa604e9` |
| `ol-8.10` | `oraclelinux:8` | `sha256:05d79f2609e834b409117d2f7c1656aac3bb8264df69fac0f2d45b61a2afccda` |
| `ol-9.9` | `oraclelinux:9` | `sha256:7a825962bb3cd979816008f4fc21629bac78f489ac92786a2aa40d571b411383` |
| `opensuse-leap-15.5` | `opensuse/leap:15.5` | `sha256:9bd49bd34edb6cc81a47133201f5e7720db3e95ad86eccc4b05afcd83e49dd89` |
| `opensuse-leap-15.6` | `opensuse/leap:15.6` | `sha256:79be7751205ea84559990fb76b1bec71e38d6fad41c70a4f6c921b803b58f421` |
| `opensuse-tumbleweed` | `opensuse/tumbleweed:latest` | `sha256:83efa1d3f76a18561fcee39b587997f71d992dec272bc50b79f429578ac8eeec` |
| `photon-5.0` | `photon:5.0` | `sha256:3d7e9a35fd55277a056d9e1c54841e6b862a8df7e0caa56fa9c0453969f5329d` |
| `rocky-8.10` | `rockylinux/rockylinux:8.10` | `sha256:e8a49c5403b687db05d4d67333fa45808fbe74f36e683cec7abb1f7d0f2338c6` |
| `rocky-9.5` | `rockylinux/rockylinux:9.5` | `sha256:149fd31d916038eb1084d0e051537e279d7afcd5de0b365254e8fa3c3ef12bad` |
| `sles-12.5` | `registry.suse.com/suse/sles12sp5:latest` | `sha256:51280921c24d1aeb6fe2d396e92d43912ba5b03c006407de20ef21592425c21a` |
| `sles-15.6` | `registry.suse.com/suse/sle15:15.6` | `sha256:c4bd6f1a43a3d80e9345e75a0e115e9a34daee55120ad4ba2f14d71bd29ba1eb` |
| `ubuntu-24.04` | `ubuntu:24.04` | `sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391` |
| `void` | `ghcr.io/void-linux/void-glibc:latest` | `sha256:29553a65c00385e351b6cf4991a59f5197294f5729b87395ac122614626828b0` |
| `wolfi` | `cgr.dev/chainguard/wolfi-base:latest` | `sha256:cc7d4006ee760d035bbfb8475cabbed324d2ee400bfce8972742a318608d31fd` |

## chef/os_release

For systems without a usable container image, from <https://github.com/chef/os_release> at commit
`bea0a0a4e4b9133a62a38c65a2f344b1acbc9f51`, licensed Apache-2.0 (copy in `LICENSE.chef-os_release`).
The files are unmodified apart from the new names.

| Fixture | chef/os_release file |
|---|---|
| `almalinux-10.3` | `alma_10` |
| `centos-7` | `centos_7` |
| `coreos-766.3.0` | `coreos` |
| `endeavouros` | `endeavouros` |
| `flatcar-4459.0.0` | `flatcar` |
| `linuxmint-22.3` | `linuxmint_22` |
| `nixos-18.09` | `nixos` |
| `opensuse-leap-16.0` | `opensuseleap_16` |
| `parrot-7.4` | `parrot_7` |
| `pop-22.04` | `pop_os_22_04` |
| `raspbian-10` | `raspbian_10` |
| `raspbian-11` | `raspbian_11` |
| `rhel-9.9` | `redhat_9` |
| `rocky-10.2` | `rocky_10` |
| `sles-16.0` | `sles_16` |
| `sles_sap-12.3` | `sles_sap_12_3` |
| `suse-microos-5.1` | `suse-microos` |
| `zorin-16` | `zorin` |

## Not collected

- Fedora CoreOS: `quay.io/fedora/fedora-coreos:stable` failed to pull. Its os-release uses `ID=fedora`.
- Ubuntu Core, Talos, Bottlerocket: no container image ships the file (Talos's image has an empty one), and
  chef/os_release's `bottlerocket` file is an Amazon Linux 2 copy. Free-text cases cover them instead.
- openSUSE MicroOS (`ID=opensuse-microos`): no file found.
- `linuxmintd/mint22.1-amd64` ships Ubuntu's os-release, so Mint 22 comes from chef/os_release.
