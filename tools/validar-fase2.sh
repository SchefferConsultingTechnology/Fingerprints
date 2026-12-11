#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Roteiro guiado de validação da Fase 2 (interface) no leitor real e com o Orca
# (specs/002-gnome-mvp-ui/quickstart.md §3 e §4).
# Uso: tools/validar-fase2.sh            (todos os passos; recomeça o log)
#      tools/validar-fase2.sh 9 10      (só os passos dados; acrescenta ao log)
#      tools/validar-fase2.sh --flatpak [passos]   (o app instalado como Flatpak, Fase 3)
# Grava o resultado em specs/002-gnome-mvp-ui/validacao-manual.log
# (com --flatpak: specs/003-packaging-flatpak/validacao-flatpak.log)

set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP_ID="io.github.SchefferConsultingTechnology.Fingerprints"
FLATPAK=0
if [[ "${1:-}" == "--flatpak" ]]; then
    FLATPAK=1
    shift
fi
if ((FLATPAK)); then
    LOG="$ROOT/specs/003-packaging-flatpak/validacao-flatpak.log"
    MODE="Flatpak ($APP_ID)"
else
    LOG="$ROOT/specs/002-gnome-mvp-ui/validacao-manual.log"
    MODE="código-fonte (meson devenv)"
fi
APP_PID=""
ONLY=" $* "

bold() { printf '\n\033[1m%s\033[0m\n' "$*"; }

start_app() {
    if [[ -n "$APP_PID" ]] && kill -0 "$APP_PID" 2>/dev/null; then
        return
    fi
    if ((FLATPAK)); then
        flatpak run "$APP_ID" >>"$LOG.app" 2>&1 &
    else
        meson devenv -C "$ROOT/_build" fingerprints >>"$LOG.app" 2>&1 &
    fi
    APP_PID=$!
    sleep 2
}

stop_app() {
    if [[ -n "$APP_PID" ]] && kill -0 "$APP_PID" 2>/dev/null; then
        if ((FLATPAK)); then
            flatpak kill "$APP_ID" 2>/dev/null
        fi
        kill "$APP_PID" 2>/dev/null
        wait "$APP_PID" 2>/dev/null
    fi
    APP_PID=""
}
trap stop_app EXIT

# step NUM "título" "o que fazer (pode ter várias linhas)" "o que deve acontecer"
step() {
    local num="$1" title="$2" todo="$3" expected="$4"
    if [[ "$ONLY" != "  " && "$ONLY" != *" $num "* ]]; then
        return
    fi
    bold "Passo $num — $title"
    printf '  Faça:\n%s\n' "$(sed 's/^/    /' <<<"$todo")"
    printf '  Esperado:\n%s\n' "$(sed 's/^/    /' <<<"$expected")"
    read -r -p "  Quando terminar, Enter (ou [p] para pular): " go
    {
        echo
        echo "=== Passo $num — $title"
        echo "Esperado: $expected"
    } >>"$LOG"
    if [[ "$go" == "p" ]]; then
        echo "Resultado: PULADO" | tee -a "$LOG"
        return
    fi
    read -r -p "  Bateu com o esperado? [s/n]: " ok
    read -r -p "  Observação (opcional): " note
    echo "Resultado: ${ok:-?} | obs: ${note:-}" >>"$LOG"
}

reader_status() {
    echo "\$ fingerprints-diag status" >>"$LOG"
    "$ROOT/tools/fingerprints-diag" --lang pt_BR status 2>&1 | tee -a "$LOG"
}

if [[ "$ONLY" == "  " ]]; then
    : >"$LOG"
    : >"$LOG.app"
    echo "Validação manual da Fase 2 — $(date '+%Y-%m-%d %H:%M') — modo: $MODE" | tee -a "$LOG"
else
    printf '\n' >>"$LOG"
    echo "Repetição dos passos$ONLY— $(date '+%Y-%m-%d %H:%M') (LANGUAGE=${LANGUAGE:-padrão do sistema}) — modo: $MODE" | tee -a "$LOG"
fi
echo "Leitor: $(lsusb | grep -iE 'synaptics|finger|goodix|elan|validity' | head -1)" | tee -a "$LOG"

bold "Antes de começar"
echo "  - O app será aberto numa janela. Deixe este terminal visível ao lado."
echo "  - Quando a janela de senha aparecer, digite a senha (exceto onde o passo disser)."
if [[ "$ONLY" == "  " ]]; then
    echo "  - Estado inicial esperado: indicador esquerdo e indicador direito cadastrados."
fi
reader_status
read -r -p "  Continuar? [s/n]: " start
[[ "$start" == "s" ]] || exit 0

if ((FLATPAK)); then
    flatpak info "$APP_ID" >/dev/null 2>&1 || { echo "Flatpak $APP_ID não instalado"; exit 1; }
    echo "Permissões do pacote:" | tee -a "$LOG"
    flatpak info --show-permissions "$APP_ID" 2>&1 | sed 's/^/  /' | tee -a "$LOG"
else
    meson compile -C "$ROOT/_build" >/dev/null || { echo "Falha no build"; exit 1; }
fi
start_app

step 1 "Abrir o app" \
"Olhe a janela que abriu." \
"Cabeçalho \"Fingerprints\" com o subtítulo \"Synaptics Sensors\".
Duas mãos; indicador esquerdo e indicador direito com a digital na ponta e ✓.
Os outros oito dedos lisos."

step 2 "Apagar um dedo" \
"Clique no INDICADOR ESQUERDO → Apagar… → confirme em Apagar (digite a senha se pedir)." \
"Aviso \"Digital apagada.\" embaixo; o indicador esquerdo fica liso; o direito continua com ✓."

step 3 "Cadastro guiado" \
"Clique no INDICADOR ESQUERDO (liso). Digite a senha se pedir.
Só encoste quando aparecer \"Encoste no leitor o dedo escolhido.\"
Use o INDICADOR ESQUERDO até o fim." \
"Página \"Cadastrar Indicador esquerdo\" com só a mão esquerda.
\"0 de 9\" antes do primeiro toque; a cada toque o número sobe, os sulcos
aparecem na ponta e ela pisca. Leituras ruins mostram aviso sem subir o número.
No fim: \"Pronto! Sua digital foi cadastrada.\" com Testar agora e Concluir."

step 4 "Testar agora" \
"Clique em Testar agora e encoste o INDICADOR ESQUERDO." \
"Página \"Testar Indicador esquerdo\" → ✓ azul e \"Digital reconhecida!\".
Clique em Concluir: volta às mãos com os dois indicadores com ✓."

step 5 "Testar com o dedo errado" \
"Clique no INDICADOR DIREITO → Testar → encoste o INDICADOR ESQUERDO." \
"Aviso \"Digital não reconhecida. Tente de novo com o mesmo dedo.\" em amarelo,
com Tentar de novo e Voltar. Clique em Voltar."

step 6 "Cadastrar de novo e cancelar" \
"Clique no INDICADOR ESQUERDO → Cadastrar de novo… → leia o aviso → confirme.
Depois de 3 toques, clique em Cancelar." \
"O aviso diz que a digital atual será apagada antes.
Ao cancelar, volta às mãos; o indicador esquerdo fica LISO (a digital antiga foi apagada
antes do novo cadastro — comportamento esperado)."

step 7 "Lista alternativa" \
"Aperte Ctrl+L (ou o botão de lista no canto superior esquerdo). Depois Ctrl+L de novo." \
"Lista \"Mão esquerda\" / \"Mão direita\" com os 10 dedos; o indicador direito \"Cadastrado\"
com ✓ e menu (⋮); os outros com botão Cadastrar. Ctrl+L volta às mãos."

step 8 "Leitor em uso" \
"Abra Configurações do GNOME → Sistema → Usuários → Login por digital (deixe aberto
o diálogo de digitais). No app, clique no INDICADOR DIREITO → Testar." \
"Mensagem \"O leitor está sendo usado por outro programa. Feche-o e tente de novo.\"
com Tentar de novo. Feche o diálogo das Configurações e clique em Tentar de novo:
o teste funciona."

step 9 "Fechar no meio de um cadastro" \
"Clique no INDICADOR ESQUERDO, digite a senha, encoste 2 vezes e FECHE a janela (X)." \
"O app fecha por completo na hora (é o esperado: ele tem uma janela só).
Logo abaixo, o status do leitor responde sem demora (leitor liberado),
e o indicador esquerdo NÃO aparece (o cadastro interrompido não foi gravado)."
if [[ "$ONLY" == "  " || "$ONLY" == *" 9 "* ]]; then
    sleep 1
    reader_status
    APP_PID=""
fi

start_app
step 10 "Só teclado + Orca" \
"Ligue o Orca: Super+Alt+S. Use só o teclado:
Tab até as mãos; setas ← → percorrem os dedos (o Orca fala \"Indicador esquerdo, sem digital\");
Enter no INDICADOR ESQUERDO; faça o cadastro ouvindo o progresso; Enter em Concluir;
setas até o indicador esquerdo, Enter → menu → Apagar… → confirme.
Desligue o Orca: Super+Alt+S." \
"Cada dedo é falado com nome e estado; o progresso (\"3 de 9. Ótimo! …\") é anunciado
a cada toque; tudo funciona sem mouse; no fim só o indicador direito com ✓."

step 11 "Janela estreita e tema escuro" \
"Estreite a janela até o mínimo; depois Configurações → Aparência → Escuro (e volte)." \
"Janela estreita: mãos uma embaixo da outra. Tema escuro: desenho legível, ✓ na cor de destaque."

stop_app
bold "Status final do leitor (esperado: só o indicador direito)"
reader_status
bold "Fim. Log gravado em: $LOG"
