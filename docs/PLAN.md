# Plan

1. Tool set: list the tools, where each comes from (Ubuntu archive first, Flatpak/AppImage
   as fallback, never Snap), and what is packaged by Raye.
2. Hardening defaults: what changes compared to Raye, why, and how a user turns it back.
3. A `raye-security` metapackage that installs the set on a normal Raye install.
4. The Security image, built from the Raye image plus this repo.
5. Tests for every package and default, run before each publish.
