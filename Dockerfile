# Une seule image pour les routeurs et les postes.
FROM debian:13

RUN apt-get update \
 && apt-get install -y --no-install-recommends frr iproute2 iputils-ping procps \
 && rm -rf /var/lib/apt/lists/* \
 && sed -i 's/^ospfd=no/ospfd=yes/' /etc/frr/daemons

CMD ["sleep", "infinity"]
