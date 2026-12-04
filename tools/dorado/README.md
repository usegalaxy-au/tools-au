
## Tool versions

Dorado is distributed on
[DockerHub](https://hub.docker.com/r/nanoporetech/dorado/tags) by nanoporetech.
The containers are identified by sha256 hash, but not tagged with a version.

We can still use the containers and display the dorado version by hard-coding
both dorado version and container hash into the wrapper (see `macros.xml`).
Unfortunately you have to pull a >6 GB container and run `dorado --version` just
to check the tool version. This also prevents auto-updates of this wrapper.

You can update the list of models at the same time (see
below). **You must do this when you update the wrapper**.

## Basecalling models

The models are bundled in the container at `/models` and made available by the
`dorado_models.loc` file. 

The columns are `value`, `container_hash`, `name` and  `path`.

To update the list, modify `tool-data/dorado_models.loc.sample`.

Because models can be added and removed, models are listed **per container** in
the loc file.

Here's some code to update the loc file with models from the container with hash
`9809639e07a927bcc0f584dadd5e59674cf59f3f`. It also sorts the list, since the loc
file has no header.

```bash
export DORADO_HASH="9809639e07a927bcc0f584dadd5e59674cf59f3f"

docker run --rm "nanoporetech/dorado:sha${DORADO_HASH}" ls /models \
    | awk -v hash="${DORADO_HASH}" '{print hash "_" $0 "\t" hash "\t" $0 "\t/models/" $0}' \
    | sort -t$'\t' -k1,1V \
    > tool-data/dorado_models.loc.sample
```

With apptainer instead of Docker, replace the first line with
`apptainer exec "docker://nanoporetech/dorado:sha${DORADO_HASH}" ls /models`.

Notes:

- Dorado 1.0 dropped support for R9.4.1 flow cells. The 2.x containers ship no
  R9.4.1 models, so test data must be R10.4.1.
- The polish tool selects its models with a regex filter on `polish` in the
  model name (`polish_model_param` in `macros.xml`). `dorado polish` must be run
  with `--models-directory /models`, otherwise it downloads models from the
  internet.
- `dorado polish` only accepts BAM files aligned with `dorado aligner`, so the
  polish wrapper runs the aligner itself.
- In 2.1.1, `dorado correct` needs an NVIDIA GPU for its inference stage, and
  crashes on CPU. Its tests need Docker GPU access (`--gpus all`): see
  `test.md`. The wrapper always passes `--model-path` with a bundled HERRO
  model, because otherwise Dorado downloads one from the internet.

## Kits and Barcodes

The list of acceptable kits and barcodes is not specified in the Dorado
documentation.

A list of all sequencing kits is in [`kits.cpp`](https://github.com/nanoporetech/dorado/blob/master/dorado/models/kits.cpp)

Note that `dorado trim` does not validate `--sequencing-kit`: an unknown kit
name is silently accepted. When updating the list, leave out `__UNKNOWN_KIT__`,
and the upstream typo `SQK--260LSK114-XL-260` (present in v2.1.1).

If GNU Awk isn't installed, this extracts the same list with `grep` (adjust the
line range to the `kit::codes_map` block):

```bash
sed -n '92,186p' kits.cpp | grep -oP '\{KC::\w+,\s*\{"\K[^"]+' | sort -u
```

Parsed into XML with the following GNU Awk program:

```bash
gawk '
/namespace kit/ { in_kit_namespace = 1 } 
in_kit_namespace && /codes_map/ { in_map = 1; print "Entering kit::codes_map" } 
in_map && /^\s*\{/ { 
    if (match($0, /\{\s*KC::[A-Z0-9_]+,\s*\{\s*"([^"]+)"/, m)) 
        print "            <option value=\"" m[1] "\">" m[1] "</option>"; 
} 
/^\s*};/ { 
    if (in_map) { 
        print "Exiting kit::codes_map"; 
        exit 
    } 
}' kits.cpp
```

I believe the allowed barcodes are in [`barcode_kits.cpp`](https://github.com/nanoporetech/dorado/blob/master/dorado/utils/barcode_kits.cpp).

Parsed into XML with the following GNU Awk program:

```bash
gawk '
/kit_info_map/ { in_map = 1 } 
in_map && /^\s*\{/ { 
    if (match($0, /^\s*\{\s*"([^"]+)",/, m)) 
        print "            <option value=\"" m[1] "\">" m[1] "</option>"; 
} 
/^\s*};/ { if (in_map) exit }' barcode_kits.cpp
```
