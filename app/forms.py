
from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    PasswordField,
    SelectField,
    SubmitField
)
from wtforms.validators import (
    DataRequired,
    Email,
    Length,
    Optional,
    EqualTo
)


class RegistrationForm(FlaskForm):

    name = StringField(
        "Full Name",
        validators=[
            DataRequired(),
            Length(min=2, max=120)
        ]
    )

    email = StringField(
        "Email",
        validators=[
            Optional(),
            Email(),
            Length(max=150)
        ]
    )

    phone = StringField(
        "Phone Number",
        validators=[
            DataRequired(),
            Length(min=7, max=25)
        ]
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(min=8, max=128)
        ]
    )

    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords must match.")
        ]
    )

    language = SelectField(
        "Preferred Language",
        choices=[
            ("ur", "اردو"),
            ("en", "English"),
            ("pa", "Punjabi"),
            ("ps", "Pashto"),
            ("sd", "Sindhi"),
            ("skr", "Saraiki"),
            ("bal", "Balochi")
        ],
        default="ur"
    )

    province = StringField(
        "Province",
        validators=[Optional(), Length(max=80)]
    )

    district = StringField(
        "District",
        validators=[Optional(), Length(max=100)]
    )

    submit = SubmitField("Create Account")


class LoginForm(FlaskForm):

    identifier = StringField(
        "Email or Phone Number",
        validators=[DataRequired(), Length(max=150)]
    )

    password = PasswordField(
        "Password",
        validators=[DataRequired()]
    )

    submit = SubmitField("Login")
