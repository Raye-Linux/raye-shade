# Raye Linux Security

The cybersecurity edition of Raye Linux. Work in progress.

Raye Linux Security is built on Raye Linux (Ubuntu 26.04 LTS, no Snap) and adds what a
security workstation needs: auditing and network tools, forensics, hardening, and a
clean way to keep all of it up to date through Raye Update.

## How it is built >

This edition does not fork Raye. It adds to it:

- `packages/` Debian packages for the security tools set and the edition's defaults
  (built like every Raye package, versioned in `debian/changelog`).
- `config/` what the Security image adds on top of the Raye image built by
  [Raye-Linux/iso](https://github.com/Raye-Linux/iso).
- `docs/` the plan, the tool list and the hardening choices, with the reasons.

Updates reach users through the same Raye Update channels: Dev, Beta, Public Beta, Stable.

## Contributing

Work happens on the `dev` branch. Open pull requests against `dev`, one topic per pull
request, with tests where it makes sense. See the Raye handbook:
https://github.com/Raye-Linux/handbook

## License

GPL-3.0, like the rest of Raye Linux.
