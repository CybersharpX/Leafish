# Installation

## Requirements

- Python >= 3.10
- CMake >= 3.19 and a C++20 compiler (MSVC, clang++ or g++-12+)
- OpenSSL + zlib development libraries (Botcraft dependencies)
- Git (for the Botcraft submodule)

## From source

```bash
git clone --recurse-submodules <repo-url>
cd Leafish
git submodule update --init --recursive   # ensure Botcraft is present
pip install -e ".[dev]"
```

The first build compiles the whole Botcraft engine and can take a
while. Subsequent rebuilds are incremental.

## Selecting a Minecraft version

Botcraft is compiled for one protocol version at a time:

```bash
cmake -S . -B build -DBOTCRAFT_GAME_VERSION=1.21.11
cmake --build build --config Release
```

Valid values are listed in `external/Botcraft/CMakeLists.txt`
(`BOTCRAFT_GAME_VERSION`, default `latest`). The version must match
your server.

## From PyPI

```bash
pip install leafish
```

Wheels bundle the compiled `leafish._native` extension; no submodule or
compiler is needed.
