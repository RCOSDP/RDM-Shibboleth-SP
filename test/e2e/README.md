# E2E login test

`run.sh <image> <result-dir>` starts a disposable Shibboleth IdP and the SP image under test with the configuration in `sp/`, logs in with Playwright to a page protected by the SP, and checks the attributes the page receives. Screenshots, the browser recording, the attributes and the container logs are saved in `<result-dir>`.

Requirements: Docker, and Python with `playwright` and its Chromium (`playwright install --with-deps chromium`). Ports 18088 (SP) and 18089 (IdP) on localhost must be free.

`idp/` and `sp/attribute-map.xml` are derived from the Shibboleth fixture of RCOSDP/RDM-e2e-test-nb. RCOSDP/RDM-Shibboleth-SP and RCOSDP/CS-shibboleth-sp keep identical copies of this directory.
