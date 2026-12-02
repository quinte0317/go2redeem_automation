
"""Gestión del inicio de sesión en Go2Redeem."""

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError


EMAIL_SELECTOR = "#email"
PASSWORD_SELECTOR = "#password"
LOGIN_BUTTON_SELECTOR = "button.login-button"
LOGIN_FORM_SELECTOR = 'form[name="loginForm"]'


def login_to_go2redeem(
    page,
    email: str,
    password: str,
    timeout_ms: int = 30000,
) -> bool:

    if not email or not email.strip():
        raise ValueError(
            "El correo electrónico no puede estar vacío."
        )

    if not password:
        raise ValueError(
            "La contraseña no puede estar vacía."
        )

    if len(password) > 15:
        raise ValueError(
            "La contraseña supera los 15 caracteres permitidos."
        )

    email_field = page.locator(EMAIL_SELECTOR)
    password_field = page.locator(PASSWORD_SELECTOR)
    login_button = page.locator(LOGIN_BUTTON_SELECTOR)
    login_form = page.locator(LOGIN_FORM_SELECTOR)

    # Esperar a que los campos estén disponibles.
    email_field.wait_for(
        state="visible",
        timeout=timeout_ms
    )

    password_field.wait_for(
        state="visible",
        timeout=timeout_ms
    )

    login_button.wait_for(
        state="visible",
        timeout=timeout_ms
    )

    # Introducir las credenciales.
    email_field.fill(email.strip())
    password_field.fill(password)

    # Enviar el formulario.
    login_button.click()

    # Comprobar si desaparece el formulario.
    try:
        login_form.wait_for(
            state="hidden",
            timeout=timeout_ms
        )

    except PlaywrightTimeoutError as error:
        raise RuntimeError(
            "No se pudo confirmar el inicio de sesión. "
            "El formulario continúa visible. "
            "Comprueba si Go2Redeem muestra un error."
        ) from error

    return True

