#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Roteiro guiado de validação da Fase 1 no leitor real (quickstart.md §3).
# Uso: tools/validar-fase1.sh
# Grava o resultado em specs/001-fprintd-reader-core/validacao-manual.log

set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DIAG=("$ROOT/tools/fingerprints-diag" --lang pt_BR)
LOG="$ROOT/specs/001-fprintd-reader-core/validacao-manual.log"

# Ctrl+C deve chegar só à ferramenta, sem matar este roteiro.
trap 'true' INT

bold() { printf '\n\033[1m%s\033[0m\n' "$*"; }

: >"$LOG"
echo "Validação manual da Fase 1 — $(date '+%Y-%m-%d %H:%M')" | tee -a "$LOG"
echo "Leitor: $(lsusb | grep -iE 'synaptics|finger|goodix|elan|validity' | head -1)" | tee -a "$LOG"

# step NUM "título" "o que fazer" "o que deve aparecer" comando...
step() {
    local num="$1" title="$2" todo="$3" expected="$4"
    shift 4
    bold "Passo $num — $title"
    echo "  Faça:      $todo"
    echo "  Esperado:  $expected"
    read -r -p "  [Enter] para começar, [p] para pular: " go
    {
        echo
        echo "=== Passo $num — $title"
        echo "Esperado: $expected"
    } >>"$LOG"
    if [[ "$go" == "p" ]]; then
        echo "Resultado: PULADO" | tee -a "$LOG"
        return
    fi
    echo "\$ $*" >>"$LOG"
    "$@" 2>&1 | (trap '' INT; tee -a "$LOG")
    local code=${PIPESTATUS[0]}
    echo "(código de saída: $code)" | tee -a "$LOG"
    read -r -p "  Bateu com o esperado? [s/n]: " ok
    read -r -p "  Observação (opcional): " note
    echo "Resultado: ${ok:-?} | código $code | obs: ${note:-}" >>"$LOG"
}

bold "Antes de começar"
echo "  - Este roteiro APAGA todas as suas digitais e cadastra de novo o indicador direito."
echo "  - Quando a janela de senha aparecer, digite a senha (exceto no passo 8)."
read -r -p "  Continuar? [s/n]: " start
[[ "$start" == "s" ]] || exit 0

step 1 "Apagar tudo" \
    "digite a senha se ela for pedida" \
    "Todas as digitais foram apagadas." \
    "${DIAG[@]}" delete-all

step 2 "Status sem digitais" \
    "nada" \
    "Leitor: Synaptics Sensors (encostar, 9 toques) / Nenhum dedo cadastrado." \
    "${DIAG[@]}" status

step 3 "Testar sem digitais" \
    "nada (o leitor não deve ser acionado)" \
    "Não há digitais para testar. Cadastre um dedo primeiro." \
    "${DIAG[@]}" verify

step 4 "Cadastrar o indicador direito" \
    "encoste e levante o INDICADOR DIREITO até o fim" \
    "[1/9] … [9/9] Pronto! Sua digital foi cadastrada." \
    "${DIAG[@]}" enroll right-index-finger

step 5 "Reconhecer o dedo certo" \
    "encoste o INDICADOR DIREITO" \
    "Digital reconhecida!" \
    "${DIAG[@]}" verify right-index-finger

step 6 "Não reconhecer outro dedo" \
    "encoste o INDICADOR ESQUERDO (pode pedir mais de um toque)" \
    "Digital não reconhecida. Tente de novo com o mesmo dedo." \
    "${DIAG[@]}" verify right-index-finger

step 7 "Dedo que já tem digital" \
    "nada (não deve pedir senha nem acionar o leitor)" \
    "Esse dedo já tem uma digital. Para substituir, a atual será apagada primeiro." \
    "${DIAG[@]}" enroll right-index-finger

step 8 "Cancelar a janela de senha" \
    "quando a janela de senha abrir, clique em CANCELAR (se não abrir, anote na observação)" \
    "A ação não foi autorizada. Tente de novo e digite sua senha…" \
    bash -c 'pkcheck --revoke-temp; exec "$@"' _ "${DIAG[@]}" enroll left-index-finger

step 9 "Desistir no meio (Ctrl+C)" \
    "digite a senha, encoste o INDICADOR ESQUERDO 3 vezes e aperte Ctrl+C" \
    "[3/9] Cancelado. Você pode começar de novo quando quiser. (código de saída 130)" \
    "${DIAG[@]}" enroll left-index-finger

step 10 "Digital errada no lugar do dedo escolhido" \
    "encoste o INDICADOR DIREITO (já cadastrado) no lugar do esquerdo" \
    "Essa digital já está cadastrada, talvez como outro dedo…" \
    "${DIAG[@]}" enroll left-index-finger

step 11 "Tempo esgotado" \
    "NÃO encoste nenhum dedo e espere 60 segundos" \
    "Nenhum dedo foi detectado por um tempo, então o leitor foi liberado…" \
    "${DIAG[@]}" verify

step 12 "Status final" \
    "nada" \
    "Dedos cadastrados: Indicador direito (o esquerdo NÃO deve aparecer)" \
    "${DIAG[@]}" status

bold "Fim. Log gravado em: $LOG"
