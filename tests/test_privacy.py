from scripts.audit import scan


def test_scanner_detects_paths_and_secrets_without_returning_values():
    secret = "ghp_" + "x" * 36
    path = "/home/" + "developer/project"
    text = path + " " + secret
    assert scan(text) == ["developer_path", "possible_secret"]
    assert scan("opaque-value", ["opaque-value"]) == ["configured_secret_versioned"]


def test_scanner_distinguishes_synthetic_email_and_personal_email():
    assert not scan("persona@example.test")
    assert scan("person" + "@private" + ".invalid") == ["personal_email"]


def test_standard_ssh_transport_identity_is_not_a_personal_email():
    assert not scan("git@github.com:owner/project.git")
