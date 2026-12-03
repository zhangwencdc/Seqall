@echo off
cd /d "%~dp0"
javac -d out src/seqall/ui/*.java
java -cp out seqall.ui.Main