Zuluru - Sports league management
=================================

`Zuluru`_ is an open source, web based application to manage sports leagues:
people, teams and rosters, facilities and game slots, schedules, results,
standings, registrations and attendance. It knows basketball, volleyball,
soccer, rugby, ultimate and other sports.

This appliance includes all the standard features in `TurnKey Core`_, and on top
of that:

- Zuluru configurations:

   - Zuluru 3.5, main branch at the commit written in
     ``/usr/local/share/turnkey-zuluru/commit``, installed to /var/www/zuluru.
   - CakePHP 4.6 and updated libraries, in place of the versions of upstream,
     which have known security faults. The changes are in
     ``/usr/local/share/turnkey-zuluru`` (zuluru.patch, composer.json,
     composer.lock).
   - Scores up to 299: upstream stops at 99, too few for basketball.
   - Italy and its provinces added to Canada and the United States.
   - Periodic tasks run by /etc/cron.d/turnkey-zuluru. The time zone of Zuluru
     follows the one of the system.

     **Security note**: Updates to Zuluru may require supervision so they **ARE
     NOT** configured to install automatically.

- PHP 8.3 from packages.sury.org: Zuluru does not run on PHP 8.4 of Debian 13.
- SSL support out of the box.
- `Adminer`_ administration frontend for MySQL (listening on port 12322 - uses
  SSL).
- Postfix MTA (bound to localhost) to allow sending of email.
- Webmin modules for configuring Apache2, PHP, MySQL and Postfix.

First steps
-----------

1. Sign in as **admin** and complete the profile: Zuluru asks for it.
2. Set the time zone of the system (Confconsole, or ``timedatectl``).
3. *Configuration*, *Settings*: name of the organization, email addresses.
4. Add facilities and fields, then a league with its divisions, teams, game
   slots and at last the schedule.

Known limits
------------

- The interface is in English, French, Spanish, German and Arabic (partly).
- Prices only in Canadian or United States dollars.
- Two libraries stay at a version with known faults, because CakePHP 4 does not
  accept the corrected ones: laminas-diactoros 2.26 (medium) and flysystem 1
  (low, only for uploads to Amazon S3, not used here).
- No ready made places for countries other than the three above: add them to the
  tables *countries* and *provinces* with Adminer.

Credentials *(passwords set at first boot)*
-------------------------------------------

-  Webmin, SSH, MySQL: username **root**
-  Adminer: username **adminer**
-  Zuluru: username **admin**


.. _Zuluru: https://zuluru.org/
.. _TurnKey Core: https://www.turnkeylinux.org/core
.. _Adminer: https://www.adminer.org
