# Guest captures for #24

Snapshot ID: nl-shell-26.04 / clean (2026-12-06 02:29:15 +0100)

Capture mode: pty.spawn, output only

Dummy password length: 11

```
2026-12-29T17:12:56+01:00
LANG=en_US.UTF-8
LANGUAGE=
LC_CTYPE="en_US.UTF-8"
LC_NUMERIC="en_US.UTF-8"
LC_TIME="en_US.UTF-8"
LC_COLLATE="en_US.UTF-8"
LC_MONETARY="en_US.UTF-8"
LC_MESSAGES="en_US.UTF-8"
LC_PAPER="en_US.UTF-8"
LC_NAME="en_US.UTF-8"
LC_ADDRESS="en_US.UTF-8"
LC_TELEPHONE="en_US.UTF-8"
LC_MEASUREMENT="en_US.UTF-8"
LC_IDENTIFICATION="en_US.UTF-8"
LC_ALL=
PRETTY_NAME="Ubuntu 26.04.1 LTS"
NAME="Ubuntu"
VERSION_ID="26.04"
VERSION="26.04.1 LTS (Resolute Raccoon)"
VERSION_CODENAME=resolute
ID=ubuntu
ID_LIKE=debian
HOME_URL="https://www.ubuntu.com/"
SUPPORT_URL="https://help.ubuntu.com/"
BUG_REPORT_URL="https://bugs.launchpad.net/ubuntu/"
PRIVACY_POLICY_URL="https://www.ubuntu.com/legal/terms-and-policies/privacy-policy"
UBUNTU_CODENAME=resolute
LOGO=ubuntu-logo
7.0.0-44-generic
kvm
dpkg-query: no packages found matching doas
dpkg-query: no packages found matching opendoas
libpam-modules:amd64	1.7.0-5ubuntu3.2
libpam-runtime	1.7.0-5ubuntu3.2
login	1:4.16.0-2+really2.41.3-3ubuntu2.4
pkexec	127-2ubuntu1.1
polkitd	127-2ubuntu1.1
sudo	1.9.17p2-1ubuntu3.4
sudo-rs	0.2.13-0ubuntu1.3
util-linux	2.41.3-3ubuntu2.4
sudo-rs 0.2.13-0ubuntu1.3
==> /etc/pam.d/sudo <==
#%PAM-1.0

# Set up user limits from /etc/security/limits.conf.
session    required   pam_limits.so

session    required   pam_env.so readenv=1 user_readenv=0
session    required   pam_env.so readenv=1 envfile=/etc/default/locale user_readenv=0

@include common-auth
@include common-account
@include common-session-noninteractive

==> /etc/pam.d/su <==
#
# The PAM configuration file for the Shadow `su' service
#

# This allows root to su without passwords (normal operation)
auth       sufficient pam_rootok.so

# Uncomment this to force users to be a member of group wheel
# before they can use `su'. You can also add "group=foo"
# to the end of this line if you want to use a group other
# than the default "wheel" (but this may have side effect of
# denying "root" user, unless she's a member of "foo" or explicitly
# permitted earlier by e.g. "sufficient pam_rootok.so").
# (Replaces the `SU_WHEEL_ONLY' option from login.defs)
# auth       required   pam_wheel.so

# Uncomment this if you want wheel members to be able to
# su without a password.
# auth       sufficient pam_wheel.so trust

# Uncomment this if you want members of a specific group to not
# be allowed to use su at all.
# auth       required   pam_wheel.so deny group=nosu

# Uncomment and edit /etc/security/time.conf if you need to set
# time restrainst on su usage.
# (Replaces the `PORTTIME_CHECKS_ENAB' option from login.defs
# as well as /etc/porttime)
# account    requisite  pam_time.so

# This module parses environment configuration file(s)
# and also allows you to use an extended config
# file /etc/security/pam_env.conf.
# 
# parsing /etc/environment needs "readenv=1"
session       required   pam_env.so readenv=1
# locale variables are also kept into /etc/default/locale in etch
# reading this file *in addition to /etc/environment* does not hurt
session       required   pam_env.so readenv=1 envfile=/etc/default/locale

# Defines the MAIL environment variable
# However, userdel also needs MAIL_DIR and MAIL_FILE variables
# in /etc/login.defs to make sure that removing a user 
# also removes the user's mail spool file.
# See comments in /etc/login.defs
#
# "nopen" stands to avoid reporting new mail when su'ing to another user
session    optional   pam_mail.so nopen

# Sets up user limits according to /etc/security/limits.conf
# (Replaces the use of /etc/limits in old login)
session    required   pam_limits.so

# The standard Unix authentication modules, used with
# NIS (man nsswitch) as well as normal /etc/passwd and
# /etc/shadow entries.
@include common-auth
@include common-account
@include common-session



==> /etc/pam.d/common-auth <==
#
# /etc/pam.d/common-auth - authentication settings common to all services
#
# This file is included from other service-specific PAM config files,
# and should contain a list of the authentication modules that define
# the central authentication scheme for use on the system
# (e.g., /etc/shadow, LDAP, Kerberos, etc.).  The default is to use the
# traditional Unix authentication mechanisms.
#
# As of pam 1.0.1-6, this file is managed by pam-auth-update by default.
# To take advantage of this, it is recommended that you configure any
# local modules either before or after the default block, and use
# pam-auth-update to manage selection of other modules.  See
# pam-auth-update(8) for details.

# here are the per-package modules (the "Primary" block)
auth	[success=2 default=ignore]	pam_unix.so nullok
auth	[success=1 default=ignore]	pam_sss.so use_first_pass
# here's the fallback if no module succeeds
auth	requisite			pam_deny.so
# prime the stack with a positive return value if there isn't one already;
# this avoids us returning an error just because nothing sets a success code
# since the modules above will each just jump around
auth	required			pam_permit.so
# and here are more per-package modules (the "Additional" block)
auth	optional			pam_cap.so 
# end of pam-auth-update config
```

## sudo-default

- Started: 2026-12-29T17:12:56+01:00
- Command: `sudo true`
- Exit status: 0
- Askpass helper ran: False
- SHA-256: 8727bb9dd82df165a32ef503d760532da358f8b0484b7daec93e3824187d982f
- Outcome: FILL IN
- Replay byte range: FILL IN

```
00000000  5b 73 75 64 6f 3a 20 61 75 74 68 65 6e 74 69 63  [sudo: authentic
00000010  61 74 65 5d 20 50 61 73 73 77 6f 72 64 3a 20 2a  ate] Password: *
00000020  2a 2a 2a 2a 2a 2a 2a 2a 2a 2a 08 20 08 08 20 08  **********. .. .
00000030  08 20 08 08 20 08 08 20 08 08 20 08 08 20 08 08  . .. .. .. .. ..
00000040  20 08 08 20 08 08 20 08 08 20 08 0d 0a            .. .. .. ...
```

## sudo-env

- Started: 2026-12-29T17:13:02+01:00
- Command: `SUDO_PROMPT='[nl-shell sudo 0123456789abcdef] password: ' sudo true`
- Exit status: 0
- Askpass helper ran: False
- SHA-256: f69d47fb2a56197ef81abad58d2a7c5142ed3e58cd2603eebb6ffd2b94369036
- Outcome: FILL IN
- Replay byte range: FILL IN

```
00000000  5b 73 75 64 6f 3a 20 5b 6e 6c 2d 73 68 65 6c 6c  [sudo: [nl-shell
00000010  20 73 75 64 6f 20 30 31 32 33 34 35 36 37 38 39   sudo 0123456789
00000020  61 62 63 64 65 66 5d 20 70 61 73 73 77 6f 72 64  abcdef] password
00000030  3a 20 5d 20 50 61 73 73 77 6f 72 64 3a 20 2a 2a  : ] Password: **
00000040  2a 2a 2a 2a 2a 2a 2a 2a 2a 08 20 08 08 20 08 08  *********. .. ..
00000050  20 08 08 20 08 08 20 08 08 20 08 08 20 08 08 20   .. .. .. .. .. 
00000060  08 08 20 08 08 20 08 08 20 08 0d 0a              .. .. .. ...
```

## sudo-option

- Started: 2026-12-29T17:13:09+01:00
- Command: `sudo -p 'OPT: ' true`
- Exit status: 0
- Askpass helper ran: False
- SHA-256: e27bcccd5a49a029327d733d04d572d0bedc5667aef5f4e73471e4475315ab07
- Outcome: FILL IN
- Replay byte range: FILL IN

```
00000000  5b 73 75 64 6f 3a 20 4f 50 54 3a 20 5d 20 50 61  [sudo: OPT: ] Pa
00000010  73 73 77 6f 72 64 3a 20 2a 2a 2a 2a 2a 2a 2a 2a  ssword: ********
00000020  2a 2a 2a 08 20 08 08 20 08 08 20 08 08 20 08 08  ***. .. .. .. ..
00000030  20 08 08 20 08 08 20 08 08 20 08 08 20 08 08 20   .. .. .. .. .. 
00000040  08 08 20 08 0d 0a                                .. ...
```

## sudo-option-over-env

- Started: 2026-12-29T17:13:15+01:00
- Command: `SUDO_PROMPT='ENV: ' sudo -p 'OPT: ' true`
- Exit status: 0
- Askpass helper ran: False
- SHA-256: e27bcccd5a49a029327d733d04d572d0bedc5667aef5f4e73471e4475315ab07
- Outcome: FILL IN
- Replay byte range: FILL IN

```
00000000  5b 73 75 64 6f 3a 20 4f 50 54 3a 20 5d 20 50 61  [sudo: OPT: ] Pa
00000010  73 73 77 6f 72 64 3a 20 2a 2a 2a 2a 2a 2a 2a 2a  ssword: ********
00000020  2a 2a 2a 08 20 08 08 20 08 08 20 08 08 20 08 08  ***. .. .. .. ..
00000030  20 08 08 20 08 08 20 08 08 20 08 08 20 08 08 20   .. .. .. .. .. 
00000040  08 08 20 08 0d 0a                                .. ...
```

## sudo-askpass-configured

- Started: 2026-12-29T17:13:21+01:00
- Command: `SUDO_ASKPASS='<private>/askpass' sudo -A true`
- Exit status: 0
- Askpass helper ran: True
- SHA-256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
- Outcome: FILL IN
- Replay byte range: FILL IN

```
(no output)
```

## sudo-askpass-unconfigured

- Started: 2026-12-29T17:13:21+01:00
- Command: `sudo -A true`
- Exit status: 1
- Askpass helper ran: False
- SHA-256: 1dfb32071cb1812c89aa6f2768fc29ad21f73c5ff9519b763f45ef5167b63c07
- Outcome: FILL IN
- Replay byte range: FILL IN

```
00000000  73 75 64 6f 3a 20 4e 6f 20 61 73 6b 70 61 73 73  sudo: No askpass
00000010  20 70 72 6f 67 72 61 6d 20 73 70 65 63 69 66 69   program specifi
00000020  65 64 20 69 6e 20 53 55 44 4f 5f 41 53 4b 50 41  ed in SUDO_ASKPA
00000030  53 53 0d 0a                                      SS..
```

## sudo-pwfeedback

- Started: 2026-12-29T17:13:21+01:00
- Command: `sudo true`
- Exit status: 0
- Askpass helper ran: False
- SHA-256: 8727bb9dd82df165a32ef503d760532da358f8b0484b7daec93e3824187d982f
- Outcome: FILL IN
- Replay byte range: FILL IN

```
00000000  5b 73 75 64 6f 3a 20 61 75 74 68 65 6e 74 69 63  [sudo: authentic
00000010  61 74 65 5d 20 50 61 73 73 77 6f 72 64 3a 20 2a  ate] Password: *
00000020  2a 2a 2a 2a 2a 2a 2a 2a 2a 2a 08 20 08 08 20 08  **********. .. .
00000030  08 20 08 08 20 08 08 20 08 08 20 08 08 20 08 08  . .. .. .. .. ..
00000040  20 08 08 20 08 08 20 08 08 20 08 0d 0a            .. .. .. ...
```

## sudo-cache

- Started: 2026-12-29T17:13:29+01:00
- Command: `echo '== cold'; sudo true; echo "exit $?"
echo '== warm'; sudo true; echo "exit $?"
sudo -k
echo '== after-invalidation'; sudo true; echo "exit $?"`
- Exit status: 0
- Askpass helper ran: False
- SHA-256: 3eed304c9a3f41097cce780c4bef1b130710368ee5d2be8a2872dce46e715f2b
- Outcome: FILL IN
- Replay byte range: FILL IN

```
00000000  3d 3d 20 63 6f 6c 64 0d 0a 5b 73 75 64 6f 3a 20  == cold..[sudo: 
00000010  61 75 74 68 65 6e 74 69 63 61 74 65 5d 20 50 61  authenticate] Pa
00000020  73 73 77 6f 72 64 3a 20 2a 2a 2a 2a 2a 2a 2a 2a  ssword: ********
00000030  2a 2a 2a 08 20 08 08 20 08 08 20 08 08 20 08 08  ***. .. .. .. ..
00000040  20 08 08 20 08 08 20 08 08 20 08 08 20 08 08 20   .. .. .. .. .. 
00000050  08 08 20 08 0d 0a 65 78 69 74 20 30 0d 0a 3d 3d  .. ...exit 0..==
00000060  20 77 61 72 6d 0d 0a 65 78 69 74 20 30 0d 0a 3d   warm..exit 0..=
00000070  3d 20 61 66 74 65 72 2d 69 6e 76 61 6c 69 64 61  = after-invalida
00000080  74 69 6f 6e 0d 0a 5b 73 75 64 6f 3a 20 61 75 74  tion..[sudo: aut
00000090  68 65 6e 74 69 63 61 74 65 5d 20 50 61 73 73 77  henticate] Passw
000000a0  6f 72 64 3a 20 2a 2a 2a 2a 2a 2a 2a 2a 2a 2a 2a  ord: ***********
000000b0  08 20 08 08 20 08 08 20 08 08 20 08 08 20 08 08  . .. .. .. .. ..
000000c0  20 08 08 20 08 08 20 08 08 20 08 08 20 08 08 20   .. .. .. .. .. 
000000d0  08 0d 0a 65 78 69 74 20 30 0d 0a                 ...exit 0..
```

## su-baseline

- Started: 2026-12-29T17:13:39+01:00
- Command: `su -c true`
- Exit status: 1
- Askpass helper ran: False
- SHA-256: 8c6e7471b7a559252a69776f037ed9f26d28768302df77024697c7395c7ec278
- Outcome: FILL IN
- Replay byte range: FILL IN

```
00000000  50 61 73 73 77 6f 72 64 3a 20 0d 0a 73 75 3a 20  Password: ..su: 
00000010  41 75 74 68 65 6e 74 69 63 61 74 69 6f 6e 20 66  Authentication f
00000020  61 69 6c 75 72 65 0d 0a                          ailure..
```

## pkexec-baseline

- Started: 2026-12-29T17:13:47+01:00
- Command: `pkexec true`
- Exit status: 127
- Askpass helper ran: False
- SHA-256: eb2e3b25c001235cac3368d020923872cea156b7990eaa4607a017702a25fff7
- Outcome: FILL IN
- Replay byte range: FILL IN

```
00000000  1b 5b 31 3b 33 31 6d 3d 3d 3d 3d 20 41 55 54 48  .[1;31m==== AUTH
00000010  45 4e 54 49 43 41 54 49 4e 47 20 46 4f 52 20 6f  ENTICATING FOR o
00000020  72 67 2e 66 72 65 65 64 65 73 6b 74 6f 70 2e 70  rg.freedesktop.p
00000030  6f 6c 69 63 79 6b 69 74 2e 65 78 65 63 20 3d 3d  olicykit.exec ==
00000040  3d 3d 0d 0a 1b 5b 30 6d 41 75 74 68 65 6e 74 69  ==...[0mAuthenti
00000050  63 61 74 69 6f 6e 20 69 73 20 6e 65 65 64 65 64  cation is needed
00000060  20 74 6f 20 72 75 6e 20 60 2f 75 73 72 2f 62 69   to run `/usr/bi
00000070  6e 2f 74 72 75 65 27 20 61 73 20 74 68 65 20 73  n/true' as the s
00000080  75 70 65 72 20 75 73 65 72 0d 0a 4d 75 6c 74 69  uper user..Multi
00000090  70 6c 65 20 69 64 65 6e 74 69 74 69 65 73 20 63  ple identities c
000000a0  61 6e 20 62 65 20 75 73 65 64 20 66 6f 72 20 61  an be used for a
000000b0  75 74 68 65 6e 74 69 63 61 74 69 6f 6e 3a 0d 0a  uthentication:..
000000c0  20 31 2e 20 20 54 68 72 6f 77 61 77 61 79 20 28   1.  Throwaway (
000000d0  74 68 72 6f 77 61 77 61 79 29 0d 0a 20 32 2e 20  throwaway).. 2. 
000000e0  20 53 75 64 6f 20 54 65 73 74 2c 2c 2c 20 28 73   Sudo Test,,, (s
000000f0  75 64 6f 74 65 73 74 29 0d 0a 43 68 6f 6f 73 65  udotest)..Choose
00000100  20 69 64 65 6e 74 69 74 79 20 74 6f 20 61 75 74   identity to aut
00000110  68 65 6e 74 69 63 61 74 65 20 61 73 20 28 31 2d  henticate as (1-
00000120  32 29 3a 20 32 0d 0a 50 61 73 73 77 6f 72 64 3a  2): 2..Password:
00000130  20 0d 0a 0d 0a 2a 2a 20 28 70 72 6f 63 65 73 73   ....** (process
00000140  3a 31 33 37 39 37 29 3a 20 1b 5b 31 3b 33 33 6d  :13797): .[1;33m
00000150  57 41 52 4e 49 4e 47 1b 5b 30 6d 20 2a 2a 3a 20  WARNING.[0m **: 
00000160  1b 5b 33 34 6d 31 37 3a 31 34 3a 30 36 2e 35 37  .[34m17:14:06.57
00000170  31 1b 5b 30 6d 3a 20 55 6e 6b 6e 6f 77 6e 20 6c  1.[0m: Unknown l
00000180  69 6e 65 20 27 70 6f 6c 6b 69 74 2d 61 67 65 6e  ine 'polkit-agen
00000190  74 2d 68 65 6c 70 65 72 2d 31 3a 20 65 72 72 6f  t-helper-1: erro
000001a0  72 20 72 65 73 70 6f 6e 73 65 20 74 6f 20 50 6f  r response to Po
000001b0  6c 69 63 79 4b 69 74 20 64 61 65 6d 6f 6e 3a 20  licyKit daemon: 
000001c0  47 44 42 75 73 2e 45 72 72 6f 72 3a 6f 72 67 2e  GDBus.Error:org.
000001d0  66 72 65 65 64 65 73 6b 74 6f 70 2e 50 6f 6c 69  freedesktop.Poli
000001e0  63 79 4b 69 74 31 2e 45 72 72 6f 72 2e 46 61 69  cyKit1.Error.Fai
000001f0  6c 65 64 3a 20 4e 6f 20 73 65 73 73 69 6f 6e 20  led: No session 
00000200  66 6f 72 20 63 6f 6f 6b 69 65 27 20 66 72 6f 6d  for cookie' from
00000210  20 68 65 6c 70 65 72 0d 0a 1b 5b 31 3b 33 31 6d   helper...[1;31m
00000220  3d 3d 3d 3d 20 41 55 54 48 45 4e 54 49 43 41 54  ==== AUTHENTICAT
00000230  49 4f 4e 20 46 41 49 4c 45 44 20 3d 3d 3d 3d 0d  ION FAILED ====.
00000240  0a 1b 5b 30 6d 45 72 72 6f 72 20 65 78 65 63 75  ..[0mError execu
00000250  74 69 6e 67 20 63 6f 6d 6d 61 6e 64 20 61 73 20  ting command as 
00000260  61 6e 6f 74 68 65 72 20 75 73 65 72 3a 20 4e 6f  another user: No
00000270  74 20 61 75 74 68 6f 72 69 7a 65 64 0d 0a 0d 0a  t authorized....
00000280  54 68 69 73 20 69 6e 63 69 64 65 6e 74 20 68 61  This incident ha
00000290  73 20 62 65 65 6e 20 72 65 70 6f 72 74 65 64 2e  s been reported.
000002a0  0d 0a                                            ..
```

## doas-baseline

- Started: 2026-12-29T17:14:06+01:00
- Command: `command -v doas && doas true`
- Exit status: 127
- Askpass helper ran: False
- SHA-256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
- Outcome: FILL IN
- Replay byte range: FILL IN

```
(no output)
```
