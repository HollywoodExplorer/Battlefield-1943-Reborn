# Our menus' translations: glossary and rules

The menus of 1943 Reborn (our launcher, settings, server browser, pause, pop-ups) in French, German, Italian, Spanish
and Japanese. `bf/lang/<code>.json` maps each English text (the key, exactly as in the source) to its translation.
`python tools/lang_tool.py check` must pass; `python tools/lang_tool.py gen` makes `bf/src/lang_strings.inc`.

**All translations here were machine made (1 Dec 2026). Native speakers should check them before a release.**

## Rules

- Keep every `{}` / `{0}` field: the same number of fields as the English. Reorder with `{0}`, `{1}` if the sentence
  needs it (then number all of them). `{:.1f}` style fields keep their format part.
- Keep capitals where the English is in capitals (headings, buttons, captions): `QUICK PLAY` -> `PARTIE RAPIDE`.
  Sentence case stays sentence case.
- Keep the `·` (middle dot) separators, `/`, `%`, `→`, numbers and units as they are. Keep line breaks (`\n`).
- Keep key and button names as written: Enter, Esc, Tab, Space, F1-F12, A, B, X, Y, LB, RB, LT, RT, Start, View.
- Keep short: buttons and tabs are narrow. Prefer the shorter of two good words. German: avoid very long compounds
  where a shorter natural word exists.
- Address the player informally where the language allows it in games: French "vous" (games usually use vous),
  German "du", Italian "tu", Spanish "tú", Japanese plain polite (です・ます) for sentences, nouns for labels.
- Never translate: 1943 Reborn, Battlefield 1943 Reborn, Battlefield 1943, TekRantGaming, TRG Studios, ZALIAS,
  Discord, Steam, Steam Deck, GitHub, Xbox, Xbox 360, PlayStation, Windows, Linux, Vulkan, NVIDIA, AMD, Intel,
  DLSS, FSR, XeSS, FXAA, TAA, DLAA, CMAA, SMAA, VSync, HDR, FPS, MB, GB, ms, Hz, IP, UDP, port numbers.
- Map names stay as in English: Wake Island, Iwo Jima, Guadalcanal, Coral Sea.
- Mode names: **Classic**, **Night Ops**, **Daybreak**, **Reborn Operations** stay in English (they are names, like
  the game's own modes). In running text they may take the language's article ("les serveurs Night Ops").
- Player and server names, clan tags, version numbers: never in a key; if one shows, keep it.

## Terms (use these every time)

| English | French | German | Italian | Spanish | Japanese |
|---|---|---|---|---|---|
| Quick Play | Partie rapide | Schnelles Spiel | Partita rapida | Partida rápida | クイックプレイ |
| Server Browser | Liste des serveurs | Serverbrowser | Elenco server | Lista de servidores | サーバーブラウザー |
| Custom Match | Partie personnalisée | Eigenes Match | Partita personalizzata | Partida personalizada | カスタムマッチ |
| Private Match | Partie privée | Privates Match | Partita privata | Partida privada | プライベートマッチ |
| Settings | Paramètres | Einstellungen | Impostazioni | Ajustes | 設定 |
| Unlockables | Déblocages | Freischaltungen | Sbloccabili | Desbloqueables | アンロック |
| Stats & Awards | Stats et récompenses | Statistiken & Auszeichnungen | Statistiche e premi | Estadísticas y premios | 戦績とアワード |
| Leaderboards | Classements | Bestenlisten | Classifiche | Clasificaciones | ランキング |
| Achievements | Succès | Erfolge | Obiettivi | Logros | 実績 |
| Help | Aide | Hilfe | Aiuto | Ayuda | ヘルプ |
| Credits | Crédits | Mitwirkende | Riconoscimenti | Créditos | クレジット |
| News | Actualités | Neuigkeiten | Notizie | Noticias | ニュース |
| Update | Mise à jour | Update | Aggiornamento | Actualización | アップデート |
| Report an issue | Signaler un problème | Problem melden | Segnala un problema | Informar de un problema | 問題を報告 |
| Quit | Quitter | Beenden | Esci | Salir | 終了 |
| Back | Retour | Zurück | Indietro | Atrás | 戻る |
| Continue | Continuer | Weiter | Continua | Continuar | 続ける |
| Select / Choose | Choisir | Wählen | Scegli | Elegir | 選択 |
| Open | Ouvrir | Öffnen | Apri | Abrir | 開く |
| Join | Rejoindre | Beitreten | Entra | Unirse | 参加 |
| Server | Serveur | Server | Server | Servidor | サーバー |
| Player(s) | Joueur(s) | Spieler | Giocatore/i | Jugador(es) | プレイヤー |
| Soldier name | Nom de soldat | Soldatenname | Nome del soldato | Nombre de soldado | 兵士名 |
| Clan tag | Tag de clan | Clan-Tag | Tag del clan | Etiqueta de clan | クランタグ |
| Squad | Escouade | Trupp | Squadra | Escuadra | 分隊 |
| Team | Équipe | Team | Squadra | Equipo | チーム |
| Match | Partie | Match | Partita | Partida | マッチ |
| Round | Manche | Runde | Round | Ronda | ラウンド |
| Tickets | Tickets | Tickets | Ticket | Tickets | チケット |
| Bots | Bots | Bots | Bot | Bots | ボット |
| Ping | Ping | Ping | Ping | Ping | Ping |
| Region | Région | Region | Regione | Región | 地域 |
| Official servers | Serveurs officiels | Offizielle Server | Server ufficiali | Servidores oficiales | 公式サーバー |
| Trusted community servers | Serveurs communautaires de confiance | Vertrauenswürdige Community-Server | Server della community affidabili | Servidores de la comunidad de confianza | 信頼できるコミュニティサーバー |
| Game files | Fichiers du jeu | Spieldateien | File del gioco | Archivos del juego | ゲームファイル |
| Shaders | Shaders | Shader | Shader | Sombreadores | シェーダー |
| Display | Affichage | Anzeige | Schermo | Pantalla | ディスプレイ |
| Graphics | Graphismes | Grafik | Grafica | Gráficos | グラフィック |
| Audio / Sound | Son | Audio | Audio | Sonido | サウンド |
| Controls | Commandes | Steuerung | Comandi | Controles | 操作 |
| Controller | Manette | Controller | Controller | Mando | コントローラー |
| Keyboard and mouse | Clavier et souris | Tastatur und Maus | Tastiera e mouse | Teclado y ratón | キーボードとマウス |
| Button prompts | Icônes des boutons | Tastensymbole | Icone dei pulsanti | Iconos de botones | ボタン表示 |
| Voice chat | Chat vocal | Sprachchat | Chat vocale | Chat de voz | ボイスチャット |
| Open mic | Micro ouvert | Offenes Mikro | Microfono aperto | Micrófono abierto | オープンマイク |
| Push to talk | Appuyer pour parler | Push-to-Talk | Premi per parlare | Pulsar para hablar | プッシュトゥトーク |
| Field of view | Champ de vision | Sichtfeld | Campo visivo | Campo de visión | 視野角 |
| Frame rate | Fréquence d'images | Bildrate | Frame rate | Tasa de fotogramas | フレームレート |
| Resolution | Résolution | Auflösung | Risoluzione | Resolución | 解像度 |
| Preset | Préréglage | Voreinstellung | Preset | Ajuste predefinido | プリセット |
| Upscaler | Mise à l'échelle | Upscaler | Upscaler | Escalado | アップスケーラー |
| Applies at once | S'applique immédiatement | Gilt sofort | Si applica subito | Se aplica al instante | すぐに適用 |
| Applies at the next start | S'applique au prochain lancement | Gilt beim nächsten Start | Si applica al prossimo avvio | Se aplica en el próximo inicio | 次回起動時に適用 |
| Recovery code | Code de récupération | Wiederherstellungscode | Codice di recupero | Código de recuperación | 復旧コード |
| Protect your name | Protéger votre nom | Namen schützen | Proteggi il tuo nome | Proteger tu nombre | 名前を保護 |
| Early playtest | Test anticipé | Früher Spieltest | Playtest anticipato | Prueba anticipada | 早期プレイテスト |
| Main menu | Menu principal | Hauptmenü | Menu principale | Menú principal | メインメニュー |
| Pause / Paused | Pause | Pause | Pausa | Pausa | ポーズ |
| Scoreboard | Tableau des scores | Punktetafel | Tabellone | Marcador | スコアボード |
| Rank | Grade | Rang | Grado | Rango | 階級 |
| Kit / class | Classe | Klasse | Classe | Clase | 兵科 |
| Infantry / Rifleman / Scout | Infanterie / Fusilier / Éclaireur | Infanterie / Schütze / Späher | Fanteria / Fuciliere / Esploratore | Infantería / Fusilero / Explorador | 歩兵 / ライフルマン / スカウト |
| Vehicle | Véhicule | Fahrzeug | Veicolo | Vehículo | 車両 |
| Plane | Avion | Flugzeug | Aereo | Avión | 航空機 |
| Tank | Char | Panzer | Carro armato | Tanque | 戦車 |
| Jeep | Jeep | Jeep | Jeep | Jeep | ジープ |
| Boat / Landing boat | Bateau / Barge de débarquement | Boot / Landungsboot | Barca / Mezzo da sbarco | Bote / Lancha de desembarco | ボート / 上陸艇 |
| Flag / capture point | Drapeau / point de capture | Flagge / Eroberungspunkt | Bandiera / punto di conquista | Bandera / punto de captura | 旗 / 拠点 |
| Weather | Météo | Wetter | Meteo | Clima | 天候 |
| Storm | Tempête | Sturm | Tempesta | Tormenta | 嵐 |
| Night | Nuit | Nacht | Notte | Noche | 夜 |
