<?php
// Without this, two people who sign up at the same moment block each other in the
// database (gap locks of "delete, then insert") and one of them gets an error.
$config = ['Datasources' => ['default' => [
	'init' => ['SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED'],
]]];

// Links, also those in the emails, are made with the host name of the request.
// Anybody can write what he wants there: if it is not a private address or a
// local name, use the domain set at the first boot.
$site = (string) env('SITE_BASE_URL');
$domain = (string) parse_url($site, PHP_URL_HOST);
$host = strtolower((string) env('HTTP_HOST'));
$name = preg_replace('/:\d+$/', '', $host);
$local = filter_var($name, FILTER_VALIDATE_IP)
	? !filter_var($name, FILTER_VALIDATE_IP, FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE)
	: preg_match('/^[a-z0-9-]+(\.(lan|local|home\.arpa|internal))?$/', $name);

if ($domain !== '' && $domain !== 'www.example.com' && $name !== $domain && !$local) {
	$config['App'] = ['fullBaseUrl' => $site, 'domain' => preg_replace('/^(www|zuluru)\./', '', $domain)];
}
return $config;
