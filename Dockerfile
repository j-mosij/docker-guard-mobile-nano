FROM alpine:3.21

RUN apk add --no-cache tinyproxy ca-certificates curl jq bash
COPY tinyproxy.conf /etc/tinyproxy/tinyproxy.conf
COPY guard-entrypoint.sh /usr/local/bin/guard-entrypoint.sh
RUN chmod +x /usr/local/bin/guard-entrypoint.sh

USER 65534:65534
EXPOSE 8888
ENTRYPOINT ["/usr/local/bin/guard-entrypoint.sh"]
