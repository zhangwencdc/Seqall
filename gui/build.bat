@echo off
cd /d "%~dp0"
if not exist out mkdir out
javac -d out src/seqall/ui/*.java
echo Build complete.