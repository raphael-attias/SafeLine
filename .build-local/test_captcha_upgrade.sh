#!/bin/bash
# test_captcha_upgrade.sh - Script de recette automatique Anti-Bot
# Usage: ./test_captcha_upgrade.sh <url> <username> <password>
# Exemple: ./test_captcha_upgrade.sh https://safeline.home.lan:443 admin admin123
#
# Ce script teste si le message "Upgrade to Commercial Edition" apparaît
# lors du changement de challenge dans Anti-Bot

set -e

URL="${1:-https://safeline.home.lan:443}"
USER="${2:-admin}"
PASS="${3:-admin123}"

echo "=== Test Anti-Bot: Switch to Local Challenge ==="
echo "URL: $URL"
echo ""

# 1. Vérifier l'accès de base
echo "[1] Vérification accès /api/open/health..."
curl -sk "${URL}/api/open/health" | head -1

# 2. Vérifier la page captcha (sans auth pour voir le message)
echo ""
echo "[2] Vérification page Anti-Bot CAPTCHA..."
HTML=$(curl -sk "${URL}/captcha")

# Chercher les messages d'upgrade
if echo "$HTML" | grep -qi "upgrade.*commercial\|upgrade.*edition"; then
    echo "⚠️  MESSAGE D'UPGRADE DÉTECTÉ dans l'HTML"
    echo "   Contenu :"
    echo "$HTML" | grep -i "upgrade" | head -3
else
    echo "✅ Aucun message d'upgrade détecté dans l'HTML"
fi

# 3. Vérifier si le switch to local challenge existe
if echo "$HTML" | grep -qi "switch.*local.*challenge\|local.*challenge"; then
    echo "✅ Bouton 'Switch to Local Challenge' trouvé"
else
    echo "ℹ️  Pas de bouton 'Switch to Local Challenge' (peut-être déjà en local)"
fi

# 4. Test avec authentification (si fournie)
if [ -n "$USER" ] && [ -n "$PASS" ]; then
    echo ""
    echo "[3] Authentification..."
    # Cette partie nécessiterait plus de travail avec les tokens CSRF, 
    # mais on peut vérifier les endpoints API
fi

# 5. Vérifier les endpoints API licence
echo ""
echo "[4] Vérification endpoints API licence..."
curl -sk "${URL}/api/open/system/license/status" 2>/dev/null || echo "Endpoint /api/open/system/license/status non accessible (attendu si patché)"

echo ""
echo "=== Test terminé ==="
echo "Si le message d'upgrade apparaît dans l'UI, appliquez le patch CaptchaLogs et redémarrez mgt."