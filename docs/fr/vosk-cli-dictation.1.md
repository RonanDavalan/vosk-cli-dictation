% VOSK-CLI-DICTATION(1) vosk-cli-dictation | Commandes utilisateur
% Ronan Davalan
% 2026-09-18

# NOM

vosk-cli-dictation - dictée vocale hors ligne, disponible pour tout le système, pour la ligne de commande.

# SYNOPSIS

**vosk-cli-dictation** [**-l** *LANG* | **--lang** *LANG*]

vosk-cli-dictation **\--diagnose**

vosk-cli-dictation **\--version**

vosk-cli-dictation **\--download-model** [*LANG*] [**\--model-size** *small*|*big*]

vosk-cli-dictation {**\--status** | **\--toggle** | **\--dictation-on** | **\--dictation-off** | **\--finalize** | **\--cancel** | **\--sleep** | **\--wake** | **\--sleep-toggle** | **\--stop** | **\--info**}

# DESCRIPTION

**vosk-cli-dictation** est un outil de dictée en ligne de commande pour Linux, qui utilise le moteur de reconnaissance vocale hors ligne Vosk. Il écoute en continu via le microphone et tape le texte reconnu directement dans l'application qui a actuellement le focus du clavier (terminal, navigateur, éditeur ou toute autre fenêtre), ce qui lui permet d'être utilisé à l'échelle du système plutôt qu'à l'intérieur d'un seul programme.

La reconnaissance vocale s'effectue entièrement localement : aucun audio ni aucun texte transcrit n'est jamais envoyé à un service distant.

La dictée peut être démarrée et arrêtée soit par la voix (à l'aide d'une phrase d'activation et d'une phrase d'arrêt configurables, spécifiques à chaque langue), soit par des sous-commandes qui peuvent être associées à un raccourci clavier, et peut également être mise en veille pour libérer complètement le microphone et suspendre la reconnaissance lorsqu'elle n'est pas nécessaire, sans pour autant quitter le programme.

Une seule session s'exécute par utilisateur à la fois. Elle ouvre une socket Unix privée à
`$XDG_RUNTIME_DIR/vosk-cli-dictation.sock` (en mode `0600`); la même commande
utilisée avec un indicateur de contrôle (voir GESTION D'UNE SESSION EN COURS) se connecte
à cette socket au lieu de démarrer une nouvelle session.

Le texte est injecté en le plaçant dans le presse-papiers puis en simulant un collage : deux sortes d'outils sont donc nécessaires, un simulateur de frappe et un outil de presse-papiers. Sous Wayland, c'est **wtype** plus **wl-clipboard** ; si **wtype** est absent, la frappe se rabat sur **ydotool** (qui nécessite le démon `ydotoold` et un accès à `/dev/uinput`), mais **wl-clipboard** reste requis. Sous X11, c'est **xdotool** plus **xclip**. Les paquets natifs dépendent de **wl-clipboard** (le paquet Debian recommande en plus **xclip**) ; un clone Git doit les installer lui-même. Sans outil de presse-papiers, le texte dicté n'atteint jamais le presse-papiers et le collage réinsère le dernier contenu copié à la main. L'ajout de votre utilisateur au groupe `input` n'est nécessaire que pour le repli **ydotool** ; **wtype** et **xdotool** n'en ont pas besoin. **vosk-cli-dictation \--diagnose** indique quels outils, quel périphérique audio et quel accès au presse-papiers sont disponibles, puis se termine.

Les raccourcis globaux via `pynput` observent le serveur X : sous Wayland ils
n'atteignent que les fenêtres passant par XWayland, jamais une fenêtre Wayland
native active. Associez les sous-commandes de contrôle aux paramètres de
raccourcis de votre environnement de bureau pour un contrôle qui marche partout.

# OPTIONS

**-l** *LANG*, **\--lang** *LANG*
:   Force la langue de l'interface et de la reconnaissance vocale pour cette session
    (`en`, `fr`, `de`, `es` ou `zh`), en remplaçant le choix mémorisé et la valeur de
    `default_model` du fichier de configuration. *LANG* doit correspondre au nom d'un des
    modèles déclarés sous `vosk_models` dans le fichier de configuration.

**\--version**
:   Affichez la version et quittez.

**\--diagnose**
:   Vérifiez l'environnement (type de session, backend d'injection, outils, modèles,
    entrée audio, presse-papiers, socket de contrôle) et quittez. Le code de sortie est `0`
    lorsque toutes les vérifications sont réussies.

**\--download-model** [*LANG*]
:   Télécharge le modèle Vosk pour *LANG* (ou la langue courante si
    l'argument est omis) dans `~/.local/share/vosk-models/`, en vérifiant sa
    somme de contrôle, puis se termine. Un modèle est également proposé de
    façon interactive au premier lancement si aucun n'est installé.

**\--model-size** *small*|*big*
:   Avec **\--download-model** : le petit modèle (par défaut) ou le modèle
    complet (de 1,3 à 1,9 Go selon la langue, environ trois fois plus d'espace
    disque libre pendant la décompression).

# GESTION D'UNE SESSION EN COURS

Chacun des drapeaux suivants se connecte à la socket de la session en cours,
effectue l'action, affiche l'état que la session annonce en recevant la commande (`OK DICTÉE`,
`OK ÉCOUTE`, `OK VEILLE` ; l'action s'applique aussitôt après et **\--status** donne alors le nouvel état) ou `ERR <reason>`, puis se termine. Ils sont destinés à être
associés à des raccourcis clavier de bureau.

**\--status**
:   Afficher l'état actuel sans le modifier. Quand une finition est choisie, une
    seconde ligne donne ses compteurs.

**\--info**
:   Afficher tout l'état de la session en cours sur une ligne : `OK` suivi d'un
    objet JSON (`state`, `lang`, `lang_source`, `langs`, `model`, `models`,
    `loading`, `last_error`…).

**--toggle**
:   Alterner entre la dictée (DICTÉE) et l'écoute (ÉCOUTE).

**\--dictation-on**, **\--dictation-off**
:   Activer ou désactiver la dictée vocale.

**\--finalize**
:   Arrêtez la dictée et copiez le texte accumulé — équivalent à la phrase de fin.

**\--cancel**
:   Supprimer le tampon de session actuel sans taper quoi que ce soit.

**\--sleep**, **\--wake**, **\--sleep-toggle**
:   Activer, désactiver ou basculer le mode veille (VEILLE).

**\--stop**
:   Fermez proprement la session en cours.

Quatre requêtes de plus s'écrivent directement dans la socket (par exemple
`printf 'set-lang en\n' | socat - UNIX-CONNECT:$XDG_RUNTIME_DIR/vosk-cli-dictation.sock`). Elles changent une
session en cours sans la relancer :

`set-lang` *fr*|*en*|*de*|*es*|*zh*|*system*
:   Change la langue. Le modèle de cette langue, à la taille actuelle s'il est
    installé, se charge en arrière-plan et remplace l'actuel entre deux énoncés.

`set-model` *dossier*
:   Passe à un dossier de modèle installé, listé dans le champ `models` de
    **\--info**.

`set-refine` *none*|*whisper:TAILLE*
:   Change la finition de chaque énoncé par Whisper (TAILLE : *tiny*, *base*,
    *small*, *medium*, *large-v3-turbo*). La taille se charge en arrière-plan
    pendant que le texte de Vosk est tapé ; le premier usage télécharge ses poids.
    Répond `ERR unsupported` quand `faster-whisper` n'est pas installé.

`reset-selection`
:   Oublie le choix mémorisé, finition comprise, et revient à ce que donnent
    `config.yaml` ou la langue du système. Elle ne prend pas d'argument.

Les quatre répondent tout de suite `OK <état>`, ou `ERR bad-argument`,
`ERR no-model`, `ERR busy`. Si le chargement échoue, le modèle actuel reste et
`last_error` de **\--info** donne la raison. Le choix est mémorisé dans
`selection.yaml`.

# COMMANDES VOCALES

La phrase de veille et la phrase d'arrêt sont constituées de deux mots chacune et sont configurables pour chaque langue dans `language_settings.<lang>.voice_commands`. Deux mots plutôt qu'un seul afin qu'une phrase ordinaire ne les déclenche pas. Avec la configuration par défaut :

Anglais
:   Dites **"start dictation"** pour commencer, **"stop dictation"** pour terminer, et copiez le résultat dans le presse-papiers.

Français
:   **"active dictée"** / **"stop dictée"**.

Allemand
:   **"diktat starten"** / **"diktat stoppen"**.

Espagnol
:   **"iniciar dictado"** / **"terminar dictado"**.

Chinois
:   **"开始 输入"** / **"停止 输入"**. Le texte chinois s'écrit sans espace entre
    les caractères, avec la ponctuation pleine chasse (`逗号` ，, `句号` 。, `问号` ？).

Une phrase de déclenchement n'est activée que lorsque la moyenne de la confiance de reconnaissance de ses mots dépasse `recognition.confidence_threshold` (valeur par défaut `0.55`, surchargeable par langue). Une phrase d'arrêt entendue sous le seuil est absorbée — ni exécutée, ni écrite dans le document — et un indice est affiché ; répétez-la, ou utilisez `--finalize`. Pendant la dictée, un second reconnaisseur léger restreint à la phrase d'arrêt fournit un arrêt de haute confiance indépendant de ce seuil (`recognition.restricted_stop_in_dictation`, inactif par défaut, surchargeable par langue). Prononcer une phrase deux fois de suite la transcrit littéralement plutôt que de déclencher une action.

Pendant la dictée, le texte d'un énoncé est tapé quand sa fin a tenu `recognition.endpoint_hold_ms` (valeur par défaut `750`), pour qu'un mot dit après une courte pause ne se perde pas. Un arrêt par raccourci, icône ou sous-commande tape ce qui est déjà dit.

La ponctuation et la mise en forme sont également déterminées par la voix ; la liste complète, spécifique à chaque langue, est définie dans `language_settings.<lang>.punctuation` du fichier de configuration, et est affichée par le programme au démarrage.

# MODES DE DÉCLENCHEMENT

`interaction.mode` dans le fichier de configuration choisit comment une session de dictée démarre et s'arrête. Par défaut `toggle`, inchangé par rapport aux versions précédentes : un geste démarre, un geste distinct arrête (phrase vocale, raccourci ou sous-commande de contrôle). Deux autres modes :

**maintenue**
:   Pousser-pour-parler. La dictée dure exactement le temps où la touche configurée sous `hotkeys.push_to_talk` (par défaut `ctrl_r`, une touche simple, pas une combinaison) reste enfoncée. Best-effort X11/XWayland, comme les raccourcis ci-dessous ; sous Wayland natif, liez plutôt un outil de raccourcis capable de distinguer appui et relâchement (`sway bindsym --release`, `xbindkeys`) à **\--dictation-on** / **\--finalize**.

**silence**
:   Une seule pression (ou la phrase de réveil) démarre la session ; elle s'arrête et se copie seule une fois `interaction.silence_timeout_ms` (par défaut `700`, surchargeable par langue) écoulé sans sortie du décodeur, dès qu'au moins un mot a été capté — une hésitation avant de parler ne finalise jamais une session vide.

Dans les trois modes, la phrase d'arrêt vocale et **\--finalize** / **\--cancel** restent actifs comme filet de sécurité.

# RACCOURCIS CLAVIER

Les raccourcis globaux `pynput` sont activés dès qu'un serveur X est joignable et quand `hotkeys.pynput_enabled` est vrai. `pynput` observe le serveur X : sous Wayland les raccourcis n'atteignent que les fenêtres passant par XWayland (beaucoup d'applications Electron et anciennes), jamais une fenêtre Wayland native active ; les sous-commandes de contrôle liées à un raccourci de bureau couvrent toutes les fenêtres. L'écouteur `pynput` ne consomme pas non plus l'événement clavier : la combinaison atteint aussi la fenêtre active, donc l'utiliser alors que le curseur est dans un terminal insère une séquence d'échappement (par exemple `^[s` pour **Alt+S**). Pour un arrêt propre depuis n'importe quelle fenêtre, liez plutôt **\--finalize** (ou **\--toggle**, **\--sleep-toggle**) à un raccourci clavier de bureau. La configuration par défaut définit :

**Alt+H**
:   Activez ou désactivez la dictée. Cela met simplement en pause ou reprend la dictée ; cela **ne** copie **rien** dans le presse-papiers, contrairement à **Alt+S** et à la phrase d'arrêt.
    Pendant la pause, le microphone reste actif et la phrase d'activation continue de fonctionner.

**Alt+S**
: Arrête la dictée en cours et copie le texte accumulé dans le presse-papiers – équivalent à la phrase d'arrêt. La combinaison fuit aussi dans la fenêtre active (voir ci-dessus) et manque les fenêtres Wayland natives ; préférez **\--finalize** lié à un raccourci de bureau.

**Alt+W**
:   Active/désactive le mode veille, un troisième état distinct des deux précédents. En mode veille, le flux audio est interrompu (le microphone est désactivé) et la reconnaissance est bloquée, ce qui réduit l'utilisation du processeur à presque zéro. La phrase de réveil ne peut être entendue tant que le mode veille n'est pas désactivé. La fonction **Alt+W** elle-même continue de fonctionner même en mode veille, car elle ne dépend pas de l'audio. L'activation du mode veille pendant une dictée l'interrompt proprement, ce qui évite toute perte de données au milieu d'une phrase.

**Ctrl+C**
:   Quitter le programme.

Les trois premiers raccourcis clavier sont configurables dans la section `hotkeys` du fichier de configuration. **Ctrl+C** ne l'est pas : c'est le signal d'interruption standard, toujours actif et qui ne peut jamais être modifié via la configuration.

`hotkeys.push_to_talk` (par défaut `ctrl_r`) est une quatrième entrée, à touche unique, utilisée seulement quand `interaction.mode` vaut `maintenue` — voir MODES DE DÉCLENCHEMENT ci-dessus.

# COMMANDES MANUELLES

Pendant l'exécution du programme, taper l'une des commandes suivantes dans sa fenêtre de terminal et appuyer sur Entrée permet également de le contrôler :

**/cancel**
:   Interrompez la session d'enregistrement en cours sans afficher aucun texte.

**/delete-word**
:   Supprime le dernier mot saisi.

**/nl**
:   Insérer une nouvelle ligne (simule l'appui sur la touche Entrée).

# CONFIGURATION

Le comportement au moment de l'exécution est contrôlé par un fichier de configuration YAML : il permet de configurer les modèles de reconnaissance vocale disponibles, les paramètres audio, le seuil de confiance de la reconnaissance, les commandes vocales et la ponctuation spécifiques à chaque langue, les touches de raccourci, le son de notification et le thème de couleurs de la console.

Le fichier de configuration est trouvé selon la première règle correspondante ci-dessous ; une fois qu'une règle est trouvée, les règles restantes ne sont pas consultées.

1. Le chemin spécifié dans la variable d'environnement **VOSK_CONFIG**, si elle est définie. Utilisé tel quel ; jamais créé automatiquement.
2. `config/config.yaml`, par rapport au répertoire du projet, lors de l'exécution
   depuis une copie Git (mode développement).
3. `$XDG_CONFIG_HOME/vosk-cli-dictation/config.yaml` (par défaut
   `~/.config/vosk-cli-dictation/config.yaml`). Créé automatiquement lors de la première exécution, à partir du modèle par défaut, lorsque installé à partir d'un paquet natif.
4. Le modèle par défaut fourni par le paquet, en lecture seule.

La langue active est choisie, dans l'ordre suivant : l'option **\--lang**, si elle est
indiquée ; sinon le choix mémorisé (`selection.yaml`) ; sinon la valeur
`default_model` du fichier de configuration, où `system` (valeur d'usine)
désigne la langue de la session (`LC_ALL`, `LC_MESSAGES`, puis `LANG`) si un
modèle de cette langue est installé, l'anglais sinon. **\--diagnose** affiche
chaque valeur avec son origine.

Consultez **configuration.md** dans la documentation du projet pour obtenir la
référence complète de chaque clé de configuration.

# FICHIERS

`~/.config/vosk-cli-dictation/config.yaml`
:   Fichier de configuration par utilisateur (installation d'un paquet natif).

`/usr/share/vosk-cli-dictation/config.yaml`
:   Modèle de configuration d'usine (installation d'un paquet natif), en lecture seule.

`~/.local/share/vosk-models/`
:   Emplacement par défaut où les modèles acoustiques de Vosk sont recherchés (installation via un paquet natif).

`config/config.yaml`
:   Fichier de configuration utilisé lors de l'exécution à partir d'une copie de dépôt Git.

`vosk-model/`
:   Emplacement par défaut recherché pour les modèles acoustiques Vosk lorsqu'ils sont utilisés
    à partir d'une branche Git.

`~/.local/state/vosk-cli-dictation/selection.yaml`
:   Langue et modèle mémorisés depuis une session en cours ; lu au lancement
    suivant. Le supprimer revient au fichier de configuration.

`~/.local/share/vosk-cli-dictation/whisper-models/`
:   Poids de Whisper téléchargés au premier usage d'une taille (section **refine**
    du fichier de configuration).

`$XDG_RUNTIME_DIR/vosk-cli-dictation.sock`
:   Socket de contrôle de la session en cours (mode `0600`). Supprimé lors d'une
    sortie propre ; un socket obsolète laissé par un crash est détecté et
    remplacé au démarrage suivant.

# PLATEFORMES

vosk-cli-dictation est livré en paquets natifs : **Debian** 12 et suivantes et Ubuntu 24.04 et suivantes (`sudo apt install ./vosk-cli-dictation_*_all.deb`), **Fedora** (`sudo dnf install ./vosk-cli-dictation-*.noarch.rpm`), **openSUSE** Leap (`sudo zypper install ./vosk-cli-dictation-*.noarch.rpm`) et **Arch** Linux (`sudo pacman -U ./vosk-cli-dictation-*.pkg.tar.zst`). L'installation et le diagnostic sont validés en conteneur ; un conteneur ne prouve ni le microphone ni l'injection des frappes dans une session graphique.

# CODE DE RETOUR

**0**
: Le programme s'est terminé correctement, y compris après l'utilisation de **Ctrl+C**.

Non nul
:   Échec du démarrage : ni **ydotool** ni **xdotool** ne sont disponibles, aucun modèle de reconnaissance vocale n'a pu être chargé, ou le périphérique audio n'a pas pu être ouvert.

# EXEMPLES

Démarrer avec la langue par défaut du fichier de configuration :

```
vosk-cli-dictation
```

Forcez l'anglais pour cette session.

```
vosk-cli-dictation --lang en
```

# VOIR ÉGALEMENT

**vosk-cli-dictation-tray**(1), l'icône de zone de notification.

Modèles et téléchargements de Vosk : *https://alphacephei.com/vosk/models*

Page d'accueil du projet : *https://vosk.davalan.fr/*

# BUGS

Signalez les bugs dans le système de suivi des problèmes du projet :
*https://github.com/RonanDavalan/vosk-cli-dictation/issues*

# AUTEUR

Ronan Davalan, et les contributeurs mentionnés dans CONTRIBUTORS.md.
