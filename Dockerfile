FROM rockylinux:9

EXPOSE 443/tcp 80/tcp

ENV SHIBBOLETH_VERSION="3.6.1"

COPY shibboleth.repo /etc/yum.repos.d/

RUN yum -y update && yum -y install wget httpd mod_ssl shibboleth-${SHIBBOLETH_VERSION} && yum -y clean all

RUN echo "export SHIBD_USER=shibd" >> /etc/sysconfig/shibd && sed -i -e "s|log4j.appender.shibd_log=.*$|log4j.appender.shibd_log=org.apache.log4j.ConsoleAppender|" -e "s|log4j.appender.warn_log=.*$|log4j.appender.warn_log=org.apache.log4j.ConsoleAppender|" -e "s|log4j.appender.tran_log=.*$|log4j.appender.tran_log=org.apache.log4j.ConsoleAppender|" -e "s|log4j.appender.sig_log=.*$|log4j.appender.sig_log=org.apache.log4j.ConsoleAppender|" /etc/shibboleth/shibd.logger

RUN sed -i -r -e "s|^(\s*ErrorLog)\s+\S+|\1 /dev/stderr|" -e 's|^(\s*CustomLog)\s+\S+\s+(.*$)|\1 /dev/stdout \2 env=\!dontlog|' /etc/httpd/conf/httpd.conf && echo "ServerSignature Off" >> /etc/httpd/conf/httpd.conf && echo "ServerTokens Prod" >> /etc/httpd/conf/httpd.conf && rm -f /etc/httpd/conf.d/{autoindex.conf,welcome.conf}

COPY mdq-signing-cert.pem /etc/shibboleth/

COPY httpd-shibd-foreground /usr/local/bin/

RUN chmod +x /usr/local/bin/httpd-shibd-foreground

CMD ["httpd-shibd-foreground"]
