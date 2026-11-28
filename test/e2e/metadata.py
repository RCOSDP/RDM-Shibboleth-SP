"""Write the SAML metadata that the test IdP and the SP under test exchange through files."""
import argparse
from pathlib import Path
import xml.etree.ElementTree as ET

MD = 'urn:oasis:names:tc:SAML:2.0:metadata'
DS = 'http://www.w3.org/2000/09/xmldsig#'
SAML = 'urn:oasis:names:tc:SAML:2.0:protocol'
SP = 'http://localhost:18088'
IDP = 'http://localhost:18089'
ET.register_namespace('md', MD)
ET.register_namespace('ds', DS)


def metadata(path, role, certificate):
    entity = f'{SP}/shibboleth' if role == 'sp' else f'{IDP}/idp/shibboleth'
    root = ET.Element(f'{{{MD}}}EntityDescriptor', entityID=entity)
    descriptor = ET.SubElement(root, f'{{{MD}}}{"SPSSODescriptor" if role == "sp" else "IDPSSODescriptor"}',
                               protocolSupportEnumeration=SAML)
    if role == 'idp':
        extensions = ET.SubElement(descriptor, f'{{{MD}}}Extensions')
        ET.SubElement(extensions, '{urn:mace:shibboleth:metadata:1.0}Scope', regexp='false').text = 'e2e.test'
    key = ET.SubElement(descriptor, f'{{{MD}}}KeyDescriptor')
    info = ET.SubElement(key, f'{{{DS}}}KeyInfo')
    data = ET.SubElement(info, f'{{{DS}}}X509Data')
    ET.SubElement(data, f'{{{DS}}}X509Certificate').text = ''.join(
        line for line in certificate.read_text().splitlines() if not line.startswith('-----'))
    if role == 'sp':
        ET.SubElement(descriptor, f'{{{MD}}}AssertionConsumerService',
                      Binding='urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST',
                      Location=f'{SP}/Shibboleth.sso/SAML2/POST', index='0')
    else:
        ET.SubElement(descriptor, f'{{{MD}}}SingleSignOnService',
                      Binding='urn:oasis:names:tc:SAML:2.0:bindings:HTTP-Redirect',
                      Location=f'{IDP}/idp/profile/SAML2/Redirect/SSO')
    ET.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('role', choices=['sp', 'idp'])
    parser.add_argument('certificate', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    metadata(args.output, args.role, args.certificate)
