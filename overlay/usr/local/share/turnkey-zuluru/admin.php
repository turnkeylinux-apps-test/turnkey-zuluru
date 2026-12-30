<?php
// Password and email of the administrator "admin", addresses used by the emails.
// The values come from the environment, so that they do not show in "ps".
require __DIR__ . '/db.php';

$pass = (string) getenv('ZULURU_PASS');
$mail = (string) getenv('ZULURU_MAIL');
$host = preg_replace('/^(www|zuluru)\./', '', (string) parse_url((string) getenv('ZULURU_URL'), PHP_URL_HOST));
if ($pass === '' || $mail === '' || $host === '') {
	fwrite(STDERR, "password, email or address missing\n");
	exit(1);
}
$db->beginTransaction();
$db->prepare("UPDATE users SET password = ?, email = ? WHERE user_name = 'admin'")
	->execute([password_hash($pass, PASSWORD_DEFAULT), $mail]);
$set = $db->prepare("UPDATE settings SET value = ? WHERE category = 'email' AND name = ?");
foreach (['admin_email', 'incident_report_email', 'support_email'] as $name) {
	$set->execute([$mail, $name]);
}
$db->exec('DELETE FROM sessions');
$db->commit();

$row = $db->query("SELECT password, email FROM users WHERE user_name = 'admin'")->fetch();
if (!$row || !password_verify($pass, $row['password']) || $row['email'] !== $mail) {
	fwrite(STDERR, "administrator not saved\n");
	exit(1);
}
echo "Zuluru administrator updated\n";
