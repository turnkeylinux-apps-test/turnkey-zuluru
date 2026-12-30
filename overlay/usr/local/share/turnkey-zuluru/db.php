<?php
// connection with the data of the configuration of Zuluru
if (PHP_SAPI !== 'cli') {
	exit(1);
}
ini_set('display_errors', 'stderr');
$env = [];
foreach (file('/var/www/zuluru/config/.env') as $line) {
	if (preg_match('/^export (\w+)="(.*)"$/', trim($line), $m)) {
		$env[$m[1]] = $m[2];
	}
}
$db = new PDO("mysql:host=localhost;dbname={$env['SQL_DATABASE']};charset=utf8mb4",
	$env['SQL_USERNAME'], $env['SQL_PASSWORD'],
	[PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC]);
