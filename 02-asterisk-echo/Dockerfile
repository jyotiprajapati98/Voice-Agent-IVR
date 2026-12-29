# Ubuntu 24.04 ships Asterisk 20, which includes the AudioSocket module.
FROM ubuntu:24.04

RUN apt-get update \
 && apt-get install -y --no-install-recommends asterisk \
 && rm -rf /var/lib/apt/lists/*

# Remove the sample configs (they contain demo menus we don't want).
# Keep only asterisk.conf, which tells Asterisk where its folders are.
RUN find /etc/asterisk -mindepth 1 ! -name asterisk.conf -delete

# -f: stay in the foreground, so Docker can manage the process
# -vvv: print each dialplan step, so we can watch a call happen
# -U: run as the "asterisk" user instead of root
CMD ["asterisk", "-f", "-vvv", "-U", "asterisk"]
