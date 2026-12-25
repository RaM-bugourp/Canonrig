# 安全

ZIP 读取拒绝绝对路径、`..`、反斜线歧义、symlink、重复成员、加密成员、成员数/单文件/总解压上限。目录 case 拒绝 symlink。路径必须是规范 POSIX 相对路径。任何 `LOCAL-BINDINGS.local.md`、`.env`、私钥或高置信凭据模式都是 hard failure。突变 secret 仅使用显式占位标记，不生成真实凭据。
