![Light vs Dark](imagenes/portada.jpg)

# Light vs Dark – Unlimited

**[English](#english)** · **[Español](#español)**

---

## English

**The full version of the 2 vs 2 map "Light vs Dark" for SpellForce: Platinum Edition, with computer players.** Humans and Elves fight Orcs and Dark Elves around a walled city. Recommended for heroes of level 20 to 25.

Steam Workshop only accepts maps, scripts and data, not programs. The computer players of this mod are a program, so this version lives here and is installed by hand.

If you only want something quick to try, there is a [co-op edition on the Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3865616099): two maps for 1 or 2 players, without this program.

- [What it has](#what-it-has)
- [Requirements](#requirements)
- [Installation](#installation)
- [How to play](#how-to-play)
- [Playing with friends](#playing-with-friends)
- [Lower prices](#lower-prices)
- [Uninstalling](#uninstalling)
- [Known problems](#known-problems)
- [About this mod](#about-this-mod)

### What it has

- **Computer players.** They gather, build, train troops, call heroes, defend their base and attack. Each of the four seats can be you, another person, the computer or nobody. You can even watch four computers play.
- **A walled fort in the centre**, with the two hero monuments and 80 guards that attack everybody.
- **An exit portal** in the middle of the fort. Walk your hero into it to end the match, once you have won or whenever you want to leave (if you get past the guards). With friends, let them leave first: they go out one by one and you keep playing, but when the person who created the match leaves, it ends for everybody.
- **Waves of attackers.** Four camps in the centre send troops against the bases until their huts are destroyed. They do not start until somebody activates the first monument; the computer does it at once, so with computer players they start with the match. You choose who lives there: Liannon soldiers, dragon hatchlings, ice elves, mercenaries, goblins, ogres, undead, demons or imperial elves.
- **Conquests.** When a base loses its bindstone and its monument, it is destroyed and comes back with your race as a computer ally. You can tell it what to train, or to follow you.
- **21 kinds of avatar**, with their own skills, spells and equipment. Chests give your avatar what suits it best.
- Four towers around every monument, two lakes, herds to hunt, and a hidden boss on each side guarding the best chest.

| | |
|---|---|
| ![Fort](imagenes/fuerte.jpg) | ![Square](imagenes/plaza.jpg) |
| ![Wall](imagenes/muralla.jpg) | ![Base](imagenes/base.jpg) |

### Requirements

- Windows 10 or 11.
- **SpellForce: Platinum Edition from Steam, on the `publictest` branch.** In Steam: right-click the game > Properties > Betas > choose `publictest`. It is the only version this mod knows; the installer checks it.
- [Python 3.12 or newer](https://www.python.org/downloads/). In its installer, tick "Add python.exe to PATH". Nothing else has to be installed.
- About 4 GB of free disk space, because the mod works on its own copy of the game.
- A network connection (Wi-Fi or cable), even if you play alone.

### Installation

1. Open SpellForce once from Steam, get to the main menu and close it.
2. On this page, press **Code > Download ZIP** and extract it to a simple folder, for example `C:\LightVsDark`. Do not use "Program Files".
3. Double-click **`INSTALAR.bat`** (install). If Windows shows a blue warning, press "More info" > "Run anyway".
4. The installer finds the game, tells you how much it will copy and asks before starting. Type `y`.
5. When it says "Done", you can play.

The installer copies your game into the `juego_prueba` folder and changes only that copy. **Your Steam installation and your saved games are not touched.** If you move the folder later, run `INSTALAR.bat` again; it only takes a few seconds.

**Updating:** download the ZIP again, extract it over the same folder and run `INSTALAR.bat` once more. Your friends need the new `mod\Luz_contra_Oscuridad` too: everybody must have the same version.

### How to play

Double-click **`JUGAR.bat`** (play). A window opens. It is in Spanish; this is what everything means:

| In the window | Meaning |
|---|---|
| Humanos, Elfos, Orcos, Elfos oscuros | The four seats: Humans, Elves, Orcs, Dark Elves. Humans and Elves are one team |
| Yo / Otra persona / CPU / Nadie | Who plays that seat: me / another person / the computer / nobody |
| The list on the right | The kind of avatar: *Luchador pesado* heavy fighter, *Luchador ligero* light fighter, *Arquero* archer, *Ballestero* crossbowman, *Mago blanco* white mage, *elemental* elemental, *mental* mind, *oscuro* black |
| Oleadas del centro | Who lives in the camps of the centre and sends the waves |
| **1. Abrir el juego** | Opens the game |
| **2. Crear partida** | Creates the match |
| **3. Empezar** | Starts it |
| Conquistar bases derrotadas | Conquer defeated bases (on or off) |
| Pedir unidad | Ask the conquered base on the left for the unit you have chosen |
| Seguirme / Autónomo | The conquered base follows you / acts on its own |

1. Choose who plays each seat. "Yo" must be in one seat only.
2. Press **1. Abrir el juego** and wait for the main menu of the game. Do not click anything in it.
3. Press **2. Crear partida**. If friends are going to play, this is when they join.
4. Press **3. Empezar**.

**Leave the window open during the whole match**: it is what moves the computer players. If you choose "CPU" in all four seats, the computers play alone at ten times the speed.

### Playing with friends

Only the person who creates the match needs this program and Python. **Everybody else needs just the mod**, in their normal SpellForce, on the same `publictest` branch:

1. Copy the folder `mod\Luz_contra_Oscuridad` into the `mod` folder of their game (in Steam: right-click the game > Manage > Browse local files).
2. Open `modlauncher\ModLauncher.exe` in their game folder, tick "Luz contra Oscuridad" and start the game from there.
3. When you have pressed "2. Crear partida", they go to Multiplayer > LAN and join your match, in the seat you left as "Otra persona".
4. When everybody is in, press "3. Empezar".

They may bring a ready-made character: after installing, your folder `personajes` has one file for each kind of avatar. Send them one, and they copy it into the `figure_template` folder of their game.

All the PCs must be on the same local network. If Windows Firewall asks about SpellForce, allow it on private networks.

### Lower prices

Matches are shorter because units and buildings cost **40% less**, and Dark Elf units **60% less**. The game shows the real price. This only changes the copy of the game made by the installer. For your friends, the lower prices apply to their whole game while the mod is ticked in the launcher; when they untick it, the original prices come back.

### Uninstalling

1. Delete the folder of the mod. The copy of the game is inside it.
2. Delete `Documents\SpellPrueb`, where that copy keeps its files.
3. Your friends: untick the mod in the launcher and delete `mod\Luz_contra_Oscuridad`.

### Known problems

- **You need a network connection even if you play alone.** Without one, the game closes when the match is created.
- **It has not been tested between different computers**, only with several copies of the game on one PC. Joining from the normal menu of the game has not been tested either.
- It has only been tested on one PC, with Windows 11, Python 3.14 and the game in Spanish.
- Friends may see a false "you have won" message, because their game does not know that there are computer players. Ignore it and keep playing.
- If the Wi-Fi of a friend drops, even for two seconds, the game throws them out of the match.
- **Your antivirus may complain.** The program reads and writes the memory of its own copy of the game: that is how it gives orders to the computer players. It does not touch any other program and sends nothing to the Internet. All the code is here, in plain text.

### About this mod

Free to download and use.

This is an unofficial mod made by a fan. It is not made, approved or supported by THQ Nordic. SpellForce belongs to its owners. No game files are included here: the installer makes the copy from your own game.

---

## Español

**La versión completa del mapa de 2 contra 2 «Light vs Dark» para SpellForce: Platinum Edition, con jugadores llevados por el ordenador.** Humanos y elfos contra orcos y elfos oscuros, alrededor de una ciudad amurallada. Recomendado para héroes de nivel 20 a 25. Es la versión «Deslimitada».

Steam Workshop solo admite mapas, guiones y datos, no programas. Los jugadores de la CPU de este mod son un programa, así que esta versión está aquí y se instala a mano.

Si solo quieres probar algo rápido, hay una [edición cooperativa en Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3865616099): dos mapas para 1 o 2 personas, sin este programa.

- [Qué tiene](#qué-tiene)
- [Qué necesitas](#qué-necesitas)
- [Instalación](#instalación)
- [Cómo se juega](#cómo-se-juega)
- [Jugar con amigos](#jugar-con-amigos)
- [Precios rebajados](#precios-rebajados)
- [Desinstalar](#desinstalar)
- [Problemas conocidos](#problemas-conocidos)
- [Sobre este mod](#sobre-este-mod)

### Qué tiene

- **Jugadores de la CPU.** Recogen, construyen, sacan tropas, llaman a sus héroes, defienden su base y atacan. Cada uno de los cuatro puestos puede ser tuyo, de otra persona, de la CPU o de nadie. También puedes ver jugar a cuatro máquinas.
- **Un fuerte amurallado en el centro**, con los dos monumentos de héroe y 80 guardias que atacan a todos.
- **Un portal de salida** en medio del fuerte. Entra con tu héroe para terminar la partida, cuando hayas ganado o cuando quieras irte (si pasas a los guardias). Si juegas con amigos, que salgan ellos primero: se van de uno en uno y tú sigues jugando, pero cuando sale quien creó la partida se acaba para todos.
- **Oleadas.** Cuatro campamentos del centro mandan tropas contra las bases hasta que se destruyen sus cabañas. No empiezan hasta que alguien activa el primer monumento; la CPU lo hace enseguida, así que con jugadores de la CPU empiezan con la partida. Eliges quién vive en ellos: soldados de Liannon, crías de dragón, elfos de hielo, mercenarios, goblins, ogros, no muertos, demonios o elfos imperiales.
- **Conquistas.** Cuando una base pierde su piedra de vínculo y su monumento, se destruye y revive con tu raza, como aliada llevada por la CPU. Puedes pedirle unidades o que te siga.
- **21 tipos de avatar**, con sus habilidades, hechizos y equipo. Los cofres le dan a tu avatar lo que mejor le va.
- Cuatro torres alrededor de cada monumento, dos lagos, manadas para cazar y un jefe escondido a cada lado que guarda el mejor cofre.

Las imágenes están [más arriba](#what-it-has).

### Qué necesitas

- Windows 10 u 11.
- **SpellForce: Platinum Edition de Steam, en la rama `publictest`.** En Steam: clic derecho en el juego > Propiedades > Betas > elige `publictest`. Es la única versión que conoce el mod; el instalador lo comprueba.
- [Python 3.12 o más nuevo](https://www.python.org/downloads/). En su instalador, marca «Add python.exe to PATH». No hay que instalar nada más.
- Unos 4 GB libres en el disco, porque el mod trabaja con su propia copia del juego.
- Conexión de red (wifi o cable), aunque juegues solo.

### Instalación

1. Abre SpellForce una vez desde Steam, llega al menú principal y ciérralo.
2. En esta página, pulsa **Code > Download ZIP** y descomprímelo en una carpeta sencilla, por ejemplo `C:\LightVsDark`. No uses «Archivos de programa».
3. Haz doble clic en **`INSTALAR.bat`**. Si Windows enseña un aviso azul, pulsa «Más información» > «Ejecutar de todas formas».
4. El instalador busca el juego, te dice cuánto va a copiar y pregunta antes de empezar. Escribe `s`.
5. Cuando ponga «Listo», ya puedes jugar.

El instalador copia tu juego en la carpeta `juego_prueba` y solo cambia esa copia. **Tu instalación de Steam y tus partidas guardadas no se tocan.** Si luego mueves la carpeta, vuelve a pasar `INSTALAR.bat`: tarda unos segundos.

**Para actualizar:** descarga otra vez el ZIP, descomprímelo encima de la misma carpeta y vuelve a pasar `INSTALAR.bat`. Tus amigos también necesitan la carpeta `mod\Luz_contra_Oscuridad` nueva: todos tienen que llevar la misma versión.

### Cómo se juega

Haz doble clic en **`JUGAR.bat`**. Se abre una ventana:

| En la ventana | Qué es |
|---|---|
| Humanos, Elfos, Orcos, Elfos oscuros | Los cuatro puestos. Humanos y elfos son un equipo; orcos y elfos oscuros, el otro |
| Yo / Otra persona / CPU / Nadie | Quién lleva ese puesto |
| La lista de la derecha | El tipo de avatar: decide sus habilidades, sus hechizos y lo que le dan los cofres |
| Oleadas del centro | Quién vive en los campamentos del centro y manda las oleadas |
| **1. Abrir el juego** | Abre el juego |
| **2. Crear partida** | Crea la partida |
| **3. Empezar** | La empieza |
| Conquistar bases derrotadas | Si las bases que caen reviven con la raza de quien las conquista |
| Pedir unidad | Pide a la base conquistada que elijas la unidad que elijas |
| Seguirme / Autónomo | La base conquistada te sigue / actúa por su cuenta |

1. Elige quién lleva cada puesto. «Yo» va en un puesto, y solo en uno.
2. Pulsa **1. Abrir el juego** y espera al menú principal. No pulses nada en él.
3. Pulsa **2. Crear partida**. Si van a jugar amigos, este es el momento de unirse.
4. Pulsa **3. Empezar**.

**Deja la ventana abierta toda la partida**: es la que mueve a los jugadores de la CPU. Si pones «CPU» en los cuatro puestos, juegan solas a velocidad x10.

### Jugar con amigos

Solo necesita este programa y Python quien crea la partida. **Los demás necesitan solo el mod**, en su SpellForce de siempre y en la misma rama `publictest`:

1. Copian la carpeta `mod\Luz_contra_Oscuridad` dentro de la carpeta `mod` de su juego (en Steam: clic derecho en el juego > Administrar > Ver archivos locales).
2. Abren `modlauncher\ModLauncher.exe` en la carpeta de su juego, marcan «Luz contra Oscuridad» y abren el juego desde ahí.
3. Cuando hayas pulsado «2. Crear partida», van a Multijugador > LAN y se unen a tu partida, en el puesto que dejaste como «Otra persona».
4. Cuando estén todos, pulsa «3. Empezar».

Pueden traer un personaje ya hecho: después de instalar, tu carpeta `personajes` tiene un archivo por cada tipo de avatar. Mándales uno y que lo copien en la carpeta `figure_template` de su juego.

Todos los PC tienen que estar en la misma red local. Si el cortafuegos de Windows pregunta por SpellForce, permítelo en redes privadas.

### Precios rebajados

Las partidas son más cortas porque soldados y edificios cuestan un **40 % menos**, y los soldados de los elfos oscuros un **60 % menos**. El juego enseña el precio real. Solo cambia la copia del juego que hace el instalador. A tus amigos, los precios rebajados les valen para todo su juego mientras tengan marcado el mod en el lanzador; al desmarcarlo vuelven los de siempre.

### Desinstalar

1. Borra la carpeta del mod. La copia del juego está dentro.
2. Borra `Documentos\SpellPrueb`, donde esa copia guarda sus archivos.
3. Tus amigos: que desmarquen el mod en el lanzador y borren `mod\Luz_contra_Oscuridad`.

### Problemas conocidos

- **Hace falta conexión de red aunque juegues solo.** Sin ella, el juego se cierra al crear la partida.
- **No está probado entre ordenadores distintos**, solo con varias copias del juego en un mismo PC. Tampoco está probado unirse desde el menú normal del juego.
- Solo está probado en un PC, con Windows 11, Python 3.14 y el juego en español.
- A tus amigos les puede salir un aviso falso de que han ganado, porque su juego no sabe que hay jugadores de la CPU. No hay que hacerle caso.
- Si a un amigo se le corta el wifi, aunque sean dos segundos, el juego lo echa de la partida.
- **Tu antivirus puede quejarse.** El programa lee y escribe en la memoria de su propia copia del juego: así da las órdenes de los jugadores de la CPU. No toca ningún otro programa ni envía nada a Internet. Todo el código está aquí, a la vista.

### Sobre este mod

Descarga y uso libres.

Es un mod no oficial, hecho por un aficionado. No lo ha hecho, aprobado ni revisado THQ Nordic. SpellForce es de sus dueños. Aquí no hay ningún archivo del juego: el instalador hace la copia a partir del tuyo.
