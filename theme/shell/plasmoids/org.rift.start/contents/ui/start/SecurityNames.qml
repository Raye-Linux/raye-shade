// The words for the cybersecurity families and their categories. The
// catalog (securitycatalog.js) keeps ids and English category names.
import QtQuick

QtObject {
    function group(id) {
        switch (id) {
        case "scan": return i18nd("rift_shell_start", "Scanning")
        case "web": return i18nd("rift_shell_start", "Web")
        case "network": return i18nd("rift_shell_start", "Network")
        case "passwords": return i18nd("rift_shell_start", "Passwords")
        case "attack": return i18nd("rift_shell_start", "Attack")
        case "forensics": return i18nd("rift_shell_start", "Forensics")
        case "malware": return i18nd("rift_shell_start", "Malware")
        case "utilities": return i18nd("rift_shell_start", "Utilities")
        }
        return id
    }
    function hint(id) {
        switch (id) {
        case "scan": return i18nd("rift_shell_start", "Find devices, people and weak points")
        case "web": return i18nd("rift_shell_start", "Test websites and databases")
        case "network": return i18nd("rift_shell_start", "Networks, Wi-Fi and calls")
        case "passwords": return i18nd("rift_shell_start", "Check how strong passwords are")
        case "attack": return i18nd("rift_shell_start", "See how far an intruder gets")
        case "forensics": return i18nd("rift_shell_start", "Recover and study traces")
        case "malware": return i18nd("rift_shell_start", "Take programs and viruses apart")
        case "utilities": return i18nd("rift_shell_start", "Handy tools and reports")
        }
        return ""
    }
    function category(name) {
        switch (name) {
        case "Reconnaissance": return i18nd("rift_shell_start", "Reconnaissance")
        case "OSINT": return i18nd("rift_shell_start", "OSINT")
        case "Vulnerability Assessment": return i18nd("rift_shell_start", "Vulnerabilities")
        case "Web Security": return i18nd("rift_shell_start", "Websites")
        case "Databases": return i18nd("rift_shell_start", "Databases")
        case "Network Analysis": return i18nd("rift_shell_start", "Network analysis")
        case "Wireless": return i18nd("rift_shell_start", "Wireless")
        case "VoIP": return i18nd("rift_shell_start", "VoIP")
        case "Password Auditing": return i18nd("rift_shell_start", "Passwords")
        case "Exploitation": return i18nd("rift_shell_start", "Exploitation")
        case "Post-Exploitation": return i18nd("rift_shell_start", "Post-exploitation")
        case "Social Engineering": return i18nd("rift_shell_start", "Social engineering")
        case "Active Directory Auditing": return i18nd("rift_shell_start", "Active Directory")
        case "Forensics": return i18nd("rift_shell_start", "Forensics")
        case "Reverse Engineering": return i18nd("rift_shell_start", "Reverse engineering")
        case "Malware Analysis": return i18nd("rift_shell_start", "Malware analysis")
        case "Fuzzing": return i18nd("rift_shell_start", "Fuzzing")
        case "Hardware": return i18nd("rift_shell_start", "Hardware")
        case "Utilities": return i18nd("rift_shell_start", "Utilities")
        case "Reporting": return i18nd("rift_shell_start", "Reports")
        }
        return name
    }
}
