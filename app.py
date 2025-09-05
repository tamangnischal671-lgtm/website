from flask import Flask, render_template, request, redirect, url_for, flash
import smtplib

app = Flask(__name__)
app.secret_key = "nischalsecret123"

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/portfolio")
def portfolio():
    return render_template("portfolio.html")

@app.route("/services")
def services():
    return render_template("services.html")

@app.route("/testimonials")
def testimonials():
    return render_template("testimonials.html")

@app.route("/contact", methods=["GET","POST"])
def contact():
    if request.method=="POST":
        name = request.form["name"]
        email = request.form["email"]
        message = request.form.get("message","")
        service = request.form.get("service","")
        try:
            server = smtplib.SMTP("smtp.gmail.com",587)
            server.starttls()
            server.login("your_email@gmail.com","your_password")
            server.sendmail("your_email@gmail.com","your_email@gmail.com",
                            f"Subject: SPA Contact\n\nName: {name}\nEmail: {email}\nService: {service}\nMessage: {message}")
            server.quit()
            flash("Message sent successfully!","success")
        except Exception as e:
            flash("Error: "+str(e),"danger")
        return redirect(url_for("contact"))
    return render_template("contact.html")

if __name__=="__main__":
    app.run(debug=True)
