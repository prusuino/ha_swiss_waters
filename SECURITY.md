# Security Policy

## Supported Versions

Only the latest release is supported. Please update to the latest version before reporting an issue.

## Reporting a Vulnerability

This integration only reads publicly published data over HTTPS — it does not handle credentials, personal data, or write access to any external system. It talks to six hosts: `lindas.admin.ch` (hydrological data) and `environment.ld.admin.ch` (bathing water quality), both operated by the Swiss federal administration, and `tecdottir.metaodi.ch`, a community-run third-party API that republishes the City of Zurich lake temperatures. The fourth, `alplakes-api.eawag.ch`, is the lake model of Eawag (the Swiss Federal Institute of Aquatic Science and Technology) and is contacted only when a lake is set up; these requests carry a User-Agent with the integration's name, version and repository address, as the service asks of its clients, and nothing about the installation. The fifth, `www.wiewarm.ch`, is a community project that collects the water temperatures reported by baths; it is contacted only when an entry uses its baths, with one fixed request for the whole list and the same User-Agent. The sixth, `data.bafu.admin.ch`, is the data service of the FOEN; it is asked once every three months for the long-term monthly means of each station of an entry, by the station's number. Every request consists of a fixed query, a station code or the key of a lake; the location and radius you configure are applied locally and are never sent anywhere. If you still believe you have found a security issue (e.g. in how data is parsed or how entities are exposed), please report it privately via [GitHub Security Advisories](../../security/advisories/new) rather than opening a public issue.

For anything that is not security-sensitive (bugs, feature requests), please use the regular [Issues](../../issues) tab instead.
