# À réparer plus tard

## Raye Update

Règle du projet : Raye Linux reste la base et reçoit ses mises à jour
officielles ; tout ce qui est propre à Raye Shade s'ajoute par-dessus.

Reste à faire :

- **Aucun serveur ne publie les paquets de Raye Shade** (`rift-*`,
  `raye-security-*`, bureau `+rift`). Raye Update met donc à jour la base,
  jamais les ajouts de Raye Shade : il faut une nouvelle ISO. Il manque une
  clé de signature propre à Raye Shade et un dépôt où publier. Le code des
  mises à jour par GitHub vise encore `RiftOs-linux/releases` et une clé
  (`rift-archive-keyring.gpg`) que l'image n'a pas.
- **Suivre le bureau de Raye Linux** (à refaire à chaque fois, ce n'est pas un
  bug). Les paquets `+rift` gagnent toujours, même contre une version plus
  récente. À chaque nouveau bureau de Raye Linux ou d'Ubuntu (correctifs de
  sécurité compris), refaire les paquets `+rift`.

Réglé le 29 décembre 2026 (`rift-update` 1.0.8+rift5) :

- Un paquet qui serait rétrogradé est gardé à sa version, et tout le reste
  s'installe. Avant, un seul paquet bloquait toutes les mises à jour.
- Raye Update lit `raye.sources`, qui nomme lui-même `raye.list`, au lieu de
  chercher `rift.sources` et `rift.list`.
