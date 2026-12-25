# À réparer plus tard

## Raye Update (pas touché, exprès)

Règle du projet : Raye Linux reste la base et reçoit ses mises à jour
officielles ; tout ce qui est propre à Raye Shade s'ajoute par-dessus.

- **S'arrête dès qu'un paquet serait rétrogradé.** Sa commande
  (`apt-get -y -d upgrade --with-new-pkgs`) finit alors sur
  `E: Packages were downgraded and -y was used without --allow-downgrades`.
  La cause connue est réglée hors de Raye Update, par
  `iso/packages/rift-base/release/apt/00-raye-shade.pref`. Il faudrait quand
  même que Raye Update explique ce cas au lieu d'échouer.
- **Aucun serveur ne publie les paquets de Raye Shade** (`rift-*`,
  `raye-security-*`, bureau `+rift`). Raye Update met donc à jour la base,
  jamais les ajouts de Raye Shade : il faut une nouvelle ISO.
- **Suivre le bureau de Raye Linux.** Les paquets `+rift` gagnent toujours,
  même contre une version plus récente. À chaque nouveau bureau de Raye Linux
  ou d'Ubuntu (correctifs de sécurité compris), refaire les paquets `+rift`.
- `update/src/rift_update.py` lit `/etc/apt/mirrors/rift.list` ; sur l'image,
  le fichier est `/etc/apt/mirrors/raye.list`.
