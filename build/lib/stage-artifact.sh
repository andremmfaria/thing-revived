#!/usr/bin/env bash
# Artifact staging for build-image.sh: pick the real flashthing zip out of the bitbake deploy dir
# and move it into build/artifact/. Sourced, not executed: needs log(), ARTIFACT_DIR and CHECKOUT
# from the caller.

# --- 7. stage the flashthing zip into this repo's build/artifact/ ---------
# do_flashthing_zip writes TWO files per build: the real image zip
# ("*-flashthing.zip", ~390MB) and a ~9KB metadata-only companion
# ("*-flashthing-env-only.zip"). The deploy dir also holds un-dated SYMLINKS
# ("superbird-kiosk-prod-image-superbird-flashthing.zip", 66 bytes) pointing at
# the dated real files; a naive glob + cp used to pick such a symlink and
# produce a 0-byte artifact. So: resolve every candidate to its real file,
# drop env-only, dangling and tiny (< MIN_ZIP_BYTES) ones, and pick the newest
# by the real file's mtime. The copy goes to a ".partial" file (not *.zip, so
# flash-image.sh can never pick it up), is size- and integrity-checked, and
# only then renamed into place, so a failure never leaves a bogus zip behind.
# Nothing here depends on git; the date stamp comes from `date`.
MIN_ZIP_BYTES="${MIN_ZIP_BYTES:-1048576}"

zip_integrity_ok() {
  if command -v unzip >/dev/null 2>&1; then
    unzip -tq "$1" >/dev/null
  else
    python3 -m zipfile -t "$1" >/dev/null
  fi
}

stage_artifact() {
  local deploy_dir="${DEPLOY_DIR:-${CHECKOUT}/build/tmp/deploy/images/superbird}"
  local cand real size mtime best="" best_mtime=-1
  local seen=$'\n'

  if [ ! -d "${deploy_dir}" ]; then
    log "ERROR: deploy dir ${deploy_dir} does not exist"
    return 1
  fi

  for cand in "${deploy_dir}"/*flashthing*.zip; do
    [ -e "${cand}" ] || [ -L "${cand}" ] || continue
    real="$(readlink -f -- "${cand}" 2>/dev/null || true)"
    if [ -z "${real}" ] || [ ! -f "${real}" ]; then
      log "skip ${cand}: dangling symlink or not a regular file"
      continue
    fi
    case "$(basename -- "${real}")" in
      *-env-only.zip) log "skip ${cand}: env-only metadata zip"; continue ;;
    esac
    size="$(stat -c%s -- "${real}")"
    if [ "${size}" -lt "${MIN_ZIP_BYTES}" ]; then
      log "skip ${cand}: ${size} bytes < ${MIN_ZIP_BYTES}"
      continue
    fi
    case "${seen}" in *$'\n'"${real}"$'\n'*) continue ;; esac
    seen="${seen}${real}"$'\n'
    mtime="$(stat -c%Y -- "${real}")"
    if [ "${mtime}" -gt "${best_mtime}" ]; then
      best="${real}"
      best_mtime="${mtime}"
    fi
  done

  if [ -z "${best}" ]; then
    log "ERROR: no usable flashthing zip (real file >= ${MIN_ZIP_BYTES} bytes, not env-only) under ${deploy_dir}"
    return 1
  fi
  local src_size
  src_size="$(stat -c%s -- "${best}")"
  log "selected artifact: ${best} (${src_size} bytes)"

  mkdir -p "${ARTIFACT_DIR}"
  local datestamp dest partial
  datestamp="$(date +%Y%m%d)"
  dest="${ARTIFACT_DIR}/superbird-kiosk-prod-image-flashthing-${datestamp}.zip"
  partial="${dest}.partial"
  rm -f -- "${partial}"

  if ! cp -L -- "${best}" "${partial}"; then
    rm -f -- "${partial}"
    log "ERROR: copy to ${partial} failed"
    return 1
  fi
  local dest_size
  dest_size="$(stat -c%s -- "${partial}")"
  if [ "${dest_size}" -ne "${src_size}" ]; then
    rm -f -- "${partial}"
    log "ERROR: copied size ${dest_size} != source size ${src_size}"
    return 1
  fi
  if ! zip_integrity_ok "${partial}"; then
    rm -f -- "${partial}"
    log "ERROR: zip integrity test failed for the staged copy of ${best}"
    return 1
  fi
  mv -f -- "${partial}" "${dest}"
  log "done: ${dest} (${dest_size} bytes, zip test OK)"
}
