# Security policy

Please report vulnerabilities privately through [GitHub private vulnerability reporting](https://github.com/saizul/app-privacy-kit/security/advisories/new), not in public issues. You will get a reply within 5 working days.

Supported versions: the latest release.

Generated HTML escapes every value from the YAML and contains no scripts. The YAML is read with `yaml.safe_load`. Reports about HTML injection through the YAML or unsafe loading are in scope.
