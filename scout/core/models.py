from django.db import models

class Member(models.Model):
    email=models.EmailField(unique=True)
    phone=models.CharField(max_length=16,unique=True)
    email_verified=models.DateTimeField()
    phone_verified=models.DateTimeField()
    name=models.CharField(max_length=100,blank=True)
    linkedin=models.CharField(max_length=150,blank=True)
    notice=models.PositiveSmallIntegerField(default=0)
    roles=models.JSONField(default=list)
    city=models.CharField(max_length=80,blank=True)
    method=models.CharField(max_length=32,blank=True)
    resume=models.BinaryField(blank=True,default=bytes)
    trial_start=models.DateTimeField(null=True)
    trial_end=models.DateTimeField(null=True)
    paid_until=models.DateTimeField(null=True)
    review=models.BooleanField(default=False)

class Claim(models.Model):
    fingerprint=models.CharField(max_length=64,unique=True)
    owner=models.ForeignKey(Member,on_delete=models.PROTECT)

class Challenge(models.Model):
    address=models.CharField(max_length=64,unique=True)
    digest=models.CharField(max_length=64)
    created=models.DateTimeField()
    attempts=models.IntegerField(default=0)

class Limit(models.Model):
    key=models.CharField(max_length=64,unique=True)
    count=models.IntegerField(default=0)
    expires=models.DateTimeField()

class Application(models.Model):
    owner=models.ForeignKey(Member,on_delete=models.CASCADE)
    url=models.URLField(max_length=1000)
    company=models.CharField(max_length=140)
    title=models.CharField(max_length=200)
    status=models.CharField(max_length=32)
    updated=models.DateTimeField(auto_now=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['owner','url'],name='unique_member_role')]
