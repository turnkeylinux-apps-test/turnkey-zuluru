<?php
// Zuluru only knows Canada and the United States: add Italy and its provinces
require __DIR__ . '/db.php';

$add = function (string $table, string $name) use ($db) {
	$found = $db->prepare("SELECT COUNT(*) FROM $table WHERE name = ?");
	$found->execute([$name]);
	if (!$found->fetchColumn()) {
		$db->prepare("INSERT INTO $table (name) VALUES (?)")->execute([$name]);
	}
};
$list = json_decode(file_get_contents(
	'/var/www/zuluru/vendor/commerceguys/addressing/resources/subdivision/IT.json'), true);
$names = [];
foreach ($list['subdivisions'] as $key => $data) {
	$names[] = $data['name'] ?? $key;
}
sort($names);
if (count($names) < 100 || !in_array('Parma', $names)) {
	fwrite(STDERR, 'unexpected list of provinces: ' . implode(', ', $names) . "\n");
	exit(1);
}
$add('countries', 'Italy');
foreach ($names as $name) {
	$add('provinces', $name);
}
echo count($names) . " provinces of Italy\n";
