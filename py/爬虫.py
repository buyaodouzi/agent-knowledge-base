# 第一个爬虫-用程序访问网站

# 导入包

from pathlib import Path
from urllib.request import urlopen

# 网址
url = 'https://www.baidu.com/'
# 打开网址
res = urlopen(url)
# 读取内容
content = res.read().decode('utf-8')
# 导入到本地
p = Path(__file__).parent / "baidu.html" # 导入的文件地址
with open(p, "a", encoding="utf-8") as f:
    print(content, file=f) 

# 熟练使用浏览器抓包工具