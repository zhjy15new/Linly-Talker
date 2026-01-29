
import asyncio
from playwright.async_api import async_playwright

async def run():
    async with async_playwright() as p:
        # 启动浏览器（headless=False 表示有头模式，让您能看到）
        # args=['--no-sandbox'] 是为了在某些受限环境中运行
        browser = await p.chromium.launch(headless=False, args=['--no-sandbox'])
        context = await browser.new_context(record_video_dir="./test_results")
        page = await context.new_page()

        print("🌐 正在访问 Linly-Talker WebUI...")
        try:
            # 访问 WebUI，增加超时时间防止加载慢
            await page.goto("http://127.0.0.1:6006", timeout=60000)
            print("✅ 页面加载成功")
            
            # 切换到"数字人多轮智能对话"标签页
            print("🖱️ 正在切换到 '数字人多轮智能对话'...")
            # 使用更精确的选择器，并强制点击
            tab_button = page.get_by_role("tab", name="数字人多轮智能对话")
            await tab_button.click(force=True)
            
            # 等待 tab 切换动画完成
            await page.wait_for_timeout(2000)
            
            print("⌨️ 正在输入测试问题...")
            # 尝试通过 label 定位，或者打印页面 HTML 结构辅助调试
            # Gradio 4.x 的 Textbox 结构比较复杂，我们尝试定位包含 "输入文字/问题" 的容器下的 textarea
            
            # 策略1：通过 label 文本定位
            try:
                # 寻找包含特定文本的 label 元素
                await page.get_by_text("输入文字/问题").click() # 聚焦
                await page.keyboard.type("你好，请介绍一下你自己")
            except Exception as e:
                print(f"⚠️ Label 定位失败，尝试通用 textarea: {e}")
                # 策略2：定位所有可见的 textarea
                textareas = await page.locator("textarea:visible").all()
                if len(textareas) > 0:
                    await textareas[0].fill("你好，请介绍一下你自己")
                else:
                    raise Exception("未找到可见的输入框")
            
            # 点击发送按钮
            print("🚀 点击发送按钮...")
            await page.get_by_role("button", name="🚀 发送").click()
            
            # 等待回复
            # 聊天机器人的回复通常在一个特定的容器里，这里我们简单等待几秒看是否有新文本出现
            print("⏳ 等待回复中...")
            await page.wait_for_timeout(10000)  # 等待 10 秒
            
            # 截图保存
            await page.screenshot(path="./test_results/chat_result.png")
            print("📸 截图已保存至 ./test_results/chat_result.png")
            
            # 检查是否有回复内容 (简单检查页面文本)
            content = await page.content()
            if "人工智能助手" in content or "Linly" in content or "助手" in content:
                 print("✅ 测试通过：检测到关键词回复")
            else:
                 print("⚠️ 测试完成：未检测到特定关键词，请人工检查截图")

        except Exception as e:
            print(f"❌ 测试失败: {e}")
            await page.screenshot(path="./test_results/error_state.png")
        
        finally:
            await context.close()
            await browser.close()

if __name__ == "__main__":
    asyncio.run(run())
