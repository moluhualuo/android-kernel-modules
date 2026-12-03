import shutil, time
p = '/root/build/modhide/modhidectl.c'
s = open(p).read()
shutil.copy2(p, p + '.bak-' + time.strftime('%H%M%S'))

# 1) do_show: 静默试 open，失败再走 daemon（避免无意义的 open/hint 噪声）
old_show = '''static int do_show(void)
{
	int fd, ret;

	/* 场景 A：设备未被 detach（老行为或 show 已恢复），直接 open。 */
	fd = open_dev();
	if (fd >= 0) {'''
new_show = '''static int do_show(void)
{
	int fd, ret;

	/* 场景 A：设备未被 detach（老行为或 show 已恢复），直接 open。
	 * 这里不调 open_dev()：它失败会打印 open/hint 噪声，而节点不存在
	 * 恰恰是场景 B 的正常入口，控制钥匙在守护手里。 */
	fd = (opt_fd >= 0) ? (int)opt_fd
			   : open(opt_dev, O_RDWR | O_CLOEXEC);
	if (fd >= 0) {'''
assert old_show in s, 'do_show head not found'
s = s.replace(old_show, new_show, 1)

# 2) main: show 必须在统一 open 之前分派
old_disp = '''	fd = open_dev();
	if (fd < 0)
		return 3;
	g_pidfile = opt_pidfile;

	if (!strcmp(cmd, "status")) {'''
new_disp = '''	g_pidfile = opt_pidfile;

	/* show 必须先于统一 open：设备被 detach 后 /dev/<name> 已不存在，
	 * 唯一钥匙是守护进程手里那个 fd。do_show() 自己处理两种场景。 */
	if (!strcmp(cmd, "show")) {
		ret = do_show();
		goto out;
	}

	fd = open_dev();
	if (fd < 0)
		return 3;

	if (!strcmp(cmd, "status")) {'''
assert old_disp in s, 'dispatch not found'
s = s.replace(old_disp, new_disp, 1)

# 3) 删掉后面失效的 show 分支
old_branch = '''	} else if (!strcmp(cmd, "show")) {
		ret = do_show();
		goto out;	/* do_show 自管 fd 生命周期 */
	} else {'''
new_branch = '''	} else {'''
assert old_branch in s, 'old show branch not found'
s = s.replace(old_branch, new_branch, 1)

open(p, 'w').write(s)
print('modhidectl patched')
