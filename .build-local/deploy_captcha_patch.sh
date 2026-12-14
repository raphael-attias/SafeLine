#!/bin/bash
# deploy_captcha_patch.sh - Script de déploiement complet Anti-Bot
# Usage: Exécuter ce script sur le serveur piraph dans /opt/safeline
#
# Étapes:
# 1. Identifier le bon chunk CaptchaLogs
# 2. Appliquer tous les patches anti-license
# 3. Redémarrer le conteneur mgt
# 4. Vérifier les logs

set -e

SAFELINE_DIR="/opt/safeline"
PATCHES_DIR="${SAFELINE_DIR}/.build-local/fr-patch"

echo "=========================================="
echo "DÉPLOIEMENT PATCH ANTI-BOT - $(date)"
echo "=========================================="

# 1. Vérifier le répertoire
if [ ! -d "$SAFELINE_DIR" ]; then
    echo "❌ Erreur: $SAFELINE_DIR n'existe pas"
    exit 1
fi

cd "$SAFELINE_DIR"

# 2. Identifier le fichier CaptchaLogs
echo ""
echo "[1] Recherche du fichier CaptchaLogs..."
CAPTCHA_FILE=$(ls overlay-web/static/assets/*CaptchaLogs*.js 2>/dev/null | head -1)

if [ -z "$CAPTCHA_FILE" ]; then
    echo "❌ Aucun fichier CaptchaLogs trouvé"
    echo "   Fichiers disponibles:"
    ls -la overlay-web/static/assets/*.js | head -10
    exit 1
fi

echo "   Fichier trouvé: $CAPTCHA_FILE"

# 3. Vérifier les fichiers de patch
echo ""
echo "[2] Vérification des patches..."
if [ ! -f "$PATCHES_DIR/patch_captcha_complet.py" ]; then
    echo "❌ patch_captcha_complet.py non trouvé"
    exit 1
fi

if [ ! -f "$PATCHES_DIR/patch_captcha_api_kill.py" ]; then
    echo "❌ patch_captcha_api_kill.py non trouvé"
    exit 1
fi

echo "   ✓ Patches disponibles"

# 4. Sauvegarde
echo ""
echo "[3] Sauvegarde des fichiers..."
BACKUP_DIR="/tmp/safeline_backup_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"
cp "$CAPTCHA_FILE" "$BACKUP_DIR/"
echo "   Backup sauvegardé dans: $BACKUP_DIR"

# 5. Appliquer les patches
echo ""
echo "[4] Application des patches..."

echo "   → patch_captcha_complet.py..."
python3 "$PATCHES_DIR/patch_captcha_complet.py" "$CAPTCHA_FILE" "$CAPTCHA_FILE"

echo "   → patch_captcha_api_kill.py..."
python3 "$PATCHES_DIR/patch_captcha_api_kill.py" "$CAPTCHA_FILE" "$CAPTCHA_FILE"

# 6. Vérifier le résultat
echo ""
echo "[5] Vérification..."
if grep -q "__PRO_CAPTCHA_API_KILL__" "$CAPTCHA_FILE"; then
    echo "   ✅ Patch appliqué avec succès"
else
    echo "⚠️  Vérifier manuellement : grep __PRO_CAPTCHA_API_KILL__ $CAPTCHA_FILE"
fi

# 7. Redémarrer le conteneur
echo ""
echo "[6] Redémarrage du conteneur mgt..."
docker compose up -d --force-recreate mgt

# Attendre que le conteneur soit prêt
echo "   Attente de démarrage..."
sleep 5

# 8. Vérifier les logs
echo ""
echo "[7] Vérification des logs..."
docker compose logs mgt --tail=20 | grep -i "license\|captcha\|challenge\|error" | tail -10 || echo "   Pas de messages problématiques dans les logs"

echo ""
echo "=========================================="
echo "DÉPLOIEMENT TERMINÉ"
echo "=========================================="
echo "Pour tester :"
echo "  1. Ouvrir https://safeline.home.lan:443"
echo "  2. Aller dans Anti-Bot > Captcha Configuration"
echo "  3. Essayer 'Switch to Local Challenge'"
echo ""
echo "Si le message d'upgrade persiste, vérifier :"
echo "  - Les logs: docker compose logs mgt | grep -i 'upgrade'"
echo "  - Le backup: ls -la $BACKUP_DIR"