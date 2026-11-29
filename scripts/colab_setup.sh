#!/usr/bin/env bash
# Prepare a fresh Colab VM (L4) for experiments. Run ON the VM, from the repo:
#
#   bash scripts/colab_setup.sh            # vLLM + project env + ViBIRD data
#   SKIP_VLLM=1 VITS_DATA_INCLUDE="vibird/* bird/train_databases/*" bash scripts/colab_setup.sh
#                                          # CPU job: no vLLM, only the data it needs
#
# Expects the repo at /content/TLCN2 and a Hugging Face token in
# /root/.hf_token_vits (read access is enough). Getting both there from the Mac:
#
#   tar czf - --exclude=.git --exclude=.venv --exclude=data --exclude=outputs --exclude=.env . \
#     | colab ssh -s vits -i ~/.config/colab-cli/colab_ssh_ed25519 -- 'mkdir -p /content/TLCN2 && tar xzf - -C /content/TLCN2'
#   printf %s "$HF_TOKEN" | colab ssh -s vits -i ~/.config/colab-cli/colab_ssh_ed25519 -- 'umask 077; cat > /root/.hf_token_vits'
#
# Data comes from the private dataset $VITS_HF_DATA (ViBIRD questions and BIRD
# databases in the layout of data/), which downloads in minutes; the original
# BIRD server is slow from Colab. Three jobs run in parallel and log
# to /content/logs/{vllm,env,data}.log; the script waits for all of them.

set -u
REPO=/content/TLCN2
VITS_HF_DATA=${VITS_HF_DATA:-kotorii1/vits-data}
VLLM_VERSION=${VLLM_VERSION:-0.34.0}
mkdir -p /content/logs
cd "$REPO" || exit 1
export HF_TOKEN=$(cat /root/.hf_token_vits)
start=$SECONDS

if [ "${SKIP_VLLM:-0}" = 1 ]; then
  true &
else
  (uv venv /content/vllm-env --python 3.12 -q &&
    uv pip install -q --python /content/vllm-env/bin/python "vllm==$VLLM_VERSION" &&
    echo OK) > /content/logs/vllm.log 2>&1 &
fi
p_vllm=$!
(UV_PROJECT_ENVIRONMENT=/content/vits-env uv sync -q && echo OK) > /content/logs/env.log 2>&1 &
p_env=$!
include=()
set -f  # patterns are for hf, not for the shell
for pattern in ${VITS_DATA_INCLUDE:-vibird/* bird/*}; do include+=(--include "$pattern"); done
set +f
(uvx --from "huggingface_hub[hf_xet]" hf download "$VITS_HF_DATA" --repo-type dataset \
  --local-dir "$REPO/data" --max-workers 16 "${include[@]}" && echo OK) > /content/logs/data.log 2>&1 &
p_data=$!

ok=1
for name in vllm env data; do
  pid_var=p_$name
  wait "${!pid_var}" || { echo "colab_setup: $name FAILED, see /content/logs/$name.log"; ok=0; }
done
rm -rf "$REPO/data/.cache"  # hf download bookkeeping
echo "colab_setup: done in $((SECONDS - start)) s"
[ "$ok" = 1 ] && echo "colab_setup: export UV_PROJECT_ENVIRONMENT=/content/vits-env PATH=/content/vllm-env/bin:\$PATH"
