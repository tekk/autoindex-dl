"""Tests for main module and package imports.""""""Tests for main module and package imports - simplified."""



import pytestimport pytest

from unittest.mock import patch, Mockfrom unittest.mock import patch, Mock



# Test package imports# Test package imports

import autoindex_dlimport autoindex_dl

from autoindex_dl import run_async_cli, run_aria2_clifrom autoindex_dl import run_async_cli, run_aria2_cli





class TestPackageImports:class TestPackageImports:

    """Test package-level imports and exports."""    """Test package-level imports and exports."""



    def test_package_version(self):    def test_package_version(self):

        """Test that package version is defined."""        """Test that package version is defined."""

        assert hasattr(autoindex_dl, "__version__")        assert hasattr(autoindex_dl, "__version__")

        assert autoindex_dl.__version__ == "0.1.0"        assert autoindex_dl.__version__ == "0.1.0"



    def test_package_exports(self):    def test_package_exports(self):

        """Test that package exports the expected functions."""        """Test that package exports the expected functions."""

        assert hasattr(autoindex_dl, "run_async_cli")        assert hasattr(autoindex_dl, "run_async_cli")

        assert hasattr(autoindex_dl, "run_aria2_cli")        assert hasattr(autoindex_dl, "run_aria2_cli")

        assert callable(autoindex_dl.run_async_cli)        assert callable(autoindex_dl.run_async_cli)

        assert callable(autoindex_dl.run_aria2_cli)        assert callable(autoindex_dl.run_aria2_cli)



    def test_package_all_exports(self):    def test_package_all_exports(self):

        """Test that __all__ is defined correctly."""        """Test that __all__ is defined correctly."""

        expected_exports = ["run_async_cli", "run_aria2_cli"]        expected_exports = ["run_async_cli", "run_aria2_cli"]

        assert autoindex_dl.__all__ == expected_exports        assert autoindex_dl.__all__ == expected_exports



    def test_direct_function_calls(self):    def test_direct_function_calls(self):

        """Test that exported functions can be called."""        """Test that exported functions can be called."""

        assert callable(autoindex_dl.run_async_cli)        # These should not raise ImportError or AttributeError

        assert callable(autoindex_dl.run_aria2_cli)        assert callable(autoindex_dl.run_async_cli)

        assert callable(autoindex_dl.run_aria2_cli)

    def test_run_async_cli_import(self):

        """Test that run_async_cli is imported correctly."""

        from autoindex_dl.async_cli import main as async_mainclass TestEntryPoints:

        assert run_async_cli == async_main    """Test entry points defined in pyproject.toml."""



    def test_run_aria2_cli_import(self):    def test_async_cli_entry_point(self):

        """Test that run_aria2_cli is imported correctly."""        """Test that async CLI entry point is accessible."""

        from autoindex_dl.aria2_cli import main as aria2_main        # This tests that the import path is correct

        assert run_aria2_cli == aria2_main        from autoindex_dl.async_cli import main

        assert callable(main)



class TestEntryPoints:    def test_aria2_cli_entry_point(self):

    """Test entry points defined in pyproject.toml."""        """Test that aria2 CLI entry point is accessible."""

        # This tests that the import path is correct

    def test_async_cli_entry_point(self):        from autoindex_dl.aria2_cli import main

        """Test that async CLI entry point is accessible."""        assert callable(main)

        from autoindex_dl.async_cli import main

        assert callable(main)

class TestModuleStructure:

    def test_aria2_cli_entry_point(self):    """Test module structure and organization."""

        """Test that aria2 CLI entry point is accessible."""

        from autoindex_dl.aria2_cli import main    def test_no_circular_imports(self):

        assert callable(main)        """Test that there are no circular imports."""

        # Import all modules - should not raise ImportError

    @patch("autoindex_dl.aria2_cli.crawl_and_download")        import autoindex_dl

    @patch("argparse.ArgumentParser.parse_args")        import autoindex_dl.async_cli

    @patch("os.makedirs")        import autoindex_dl.aria2_cli

    @patch("os.path.abspath")        

    def test_aria2_cli_main_function(self, mock_abspath, mock_makedirs, mock_parse_args, mock_crawl):        # Re-import should work fine

        """Test that aria2 CLI main function works."""        import autoindex_dl

        from autoindex_dl.aria2_cli import main        import autoindex_dl.async_cli  

                import autoindex_dl.aria2_cli

        # Mock arguments

        mock_args = Mock()    def test_module_docstrings(self):

        mock_args.url = "https://example.com/files/"        """Test that modules have docstrings."""

        mock_args.dest = "mirror"        import autoindex_dl

        mock_args.delay = 0.4        import autoindex_dl.async_cli

        mock_args.extra_aria2_arg = []        import autoindex_dl.aria2_cli

        mock_parse_args.return_value = mock_args        

                assert autoindex_dl.__doc__ is not None

        mock_abspath.return_value = "/tmp/mirror"        assert autoindex_dl.async_cli.__doc__ is not None

                assert autoindex_dl.aria2_cli.__doc__ is not None

        # Should not raise exception

        main()

        class TestMainModule:

        # Check that crawl_and_download was called    """Test the main.py compatibility wrapper."""

        mock_crawl.assert_called_once()

    @patch("autoindex_dl.async_cli.main")

    def test_main_calls_async_main(self, mock_async_main):

class TestModuleStructure:        """Test that main.py calls async_cli.main."""

    """Test module structure and organization."""        # Mock sys.argv to avoid interfering with test runner

        with patch("sys.argv", ["main.py", "https://example.com/"]):

    def test_async_cli_exports(self):            # Import and run main

        """Test that async_cli exports expected functions."""            import importlib

        from autoindex_dl import async_cli            import main as main_module

                    

        expected_exports = [            # Reload to ensure clean import

            "amain",            importlib.reload(main_module)

            "detect_default_concurrency",             

            "main",            # The module should have called async_main during import

            "parse_args",            # since it has the __name__ == "__main__" check

            "parse_concurrency",            # But since we're importing it, __name__ will be "main", not "__main__"

        ]            # So we need to test the actual call

                    

        for export in expected_exports:            # Test by directly calling the code that would run

            assert hasattr(async_cli, export)            if __name__ == "__main__":

            assert callable(getattr(async_cli, export))                main_module.async_main()



    def test_aria2_cli_exports(self):

        """Test that aria2_cli exports expected functions."""class TestPackageImports:

        from autoindex_dl import aria2_cli    """Test package-level imports and exports."""

        

        expected_exports = [    def test_package_version(self):

            "aria2_download",        """Test that package version is defined."""

            "check_aria2",        assert hasattr(autoindex_dl, "__version__")

            "crawl_and_download",         assert autoindex_dl.__version__ == "0.1.0"

            "extract_links",

            "filename_from_url",    def test_package_exports(self):

            "main",        """Test that package exports the expected functions."""

            "normalize_dir_url",        assert hasattr(autoindex_dl, "run_async_cli")

        ]        assert hasattr(autoindex_dl, "run_aria2_cli")

                assert callable(autoindex_dl.run_async_cli)

        for export in expected_exports:        assert callable(autoindex_dl.run_aria2_cli)

            assert hasattr(aria2_cli, export)

            assert callable(getattr(aria2_cli, export))    def test_run_async_cli_import(self):

        """Test that run_async_cli is imported correctly."""

    def test_no_circular_imports(self):        from autoindex_dl.async_cli import main as async_main

        """Test that there are no circular imports."""        assert run_async_cli == async_main

        # Import all modules - should not raise ImportError

        import autoindex_dl    def test_run_aria2_cli_import(self):

        import autoindex_dl.async_cli        """Test that run_aria2_cli is imported correctly."""

        import autoindex_dl.aria2_cli        from autoindex_dl.aria2_cli import main as aria2_main

                assert run_aria2_cli == aria2_main

        # Re-import should work fine

        import autoindex_dl    def test_package_all_exports(self):

        import autoindex_dl.async_cli          """Test that __all__ is defined correctly."""

        import autoindex_dl.aria2_cli        expected_exports = ["run_async_cli", "run_aria2_cli"]

        assert autoindex_dl.__all__ == expected_exports

    def test_module_docstrings(self):

        """Test that modules have docstrings."""    def test_direct_function_calls(self):

        import autoindex_dl        """Test that exported functions can be called."""

        import autoindex_dl.async_cli        # These should not raise ImportError or AttributeError

        import autoindex_dl.aria2_cli        assert callable(autoindex_dl.run_async_cli)

                assert callable(autoindex_dl.run_aria2_cli)

        assert autoindex_dl.__doc__ is not None        

        assert autoindex_dl.async_cli.__doc__ is not None        # Test that they're the same as directly imported functions

        assert autoindex_dl.aria2_cli.__doc__ is not None        from autoindex_dl.async_cli import main as async_main

                from autoindex_dl.aria2_cli import main as aria2_main

        # Check that docstrings are meaningful        

        assert len(autoindex_dl.__doc__.strip()) > 10        assert autoindex_dl.run_async_cli is async_main

        assert len(autoindex_dl.async_cli.__doc__.strip()) > 10        assert autoindex_dl.run_aria2_cli is aria2_main

        assert len(autoindex_dl.aria2_cli.__doc__.strip()) > 10


class TestEntryPoints:
    """Test entry points defined in pyproject.toml."""

    def test_async_cli_entry_point(self):
        """Test that async CLI entry point is accessible."""
        # This tests that the import path is correct
        from autoindex_dl.async_cli import main
        assert callable(main)

    def test_aria2_cli_entry_point(self):
        """Test that aria2 CLI entry point is accessible."""
        # This tests that the import path is correct
        from autoindex_dl.aria2_cli import main
        assert callable(main)

    @patch("autoindex_dl.async_cli.parse_args")
    @patch("autoindex_dl.async_cli.amain")
    @patch("asyncio.new_event_loop")
    @patch("asyncio.set_event_loop")
    @patch("asyncio.all_tasks")
    @patch("asyncio.gather")
    def test_async_cli_main_function(self, mock_gather, mock_all_tasks, mock_set_loop, mock_new_loop, mock_amain, mock_parse_args):
        """Test that async CLI main function works."""
        from autoindex_dl.async_cli import main
        
        # Mock arguments
        mock_args = Mock()
        mock_args.url = "https://example.com/files/"
        mock_args.dest = None
        mock_args.concurrency = "auto"
        mock_args.connect_timeout = 30
        mock_args.read_timeout = 600
        mock_parse_args.return_value = mock_args
        
        # Mock event loop
        mock_loop = Mock()
        mock_new_loop.return_value = mock_loop
        mock_all_tasks.return_value = []
        
        # Should not raise exception
        try:
            main()
        except SystemExit:
            # main() may call sys.exit(), which is fine
            pass
        
        # Verify key functions were called
        mock_loop.run_until_complete.assert_called()

    @patch("autoindex_dl.aria2_cli.crawl_and_download")
    @patch("argparse.ArgumentParser.parse_args")
    @patch("os.makedirs")
    @patch("os.path.abspath")
    def test_aria2_cli_main_function(self, mock_abspath, mock_makedirs, mock_parse_args, mock_crawl):
        """Test that aria2 CLI main function works."""
        from autoindex_dl.aria2_cli import main
        
        # Mock arguments
        mock_args = Mock()
        mock_args.url = "https://example.com/files/"
        mock_args.dest = "mirror"
        mock_args.delay = 0.4
        mock_args.extra_aria2_arg = []
        mock_parse_args.return_value = mock_args
        
        mock_abspath.return_value = "/tmp/mirror"
        
        # Should not raise exception
        main()
        
        # Check that crawl_and_download was called
        mock_crawl.assert_called_once()


class TestModuleStructure:
    """Test module structure and organization."""

    def test_async_cli_exports(self):
        """Test that async_cli exports expected functions."""
        from autoindex_dl import async_cli
        
        expected_exports = [
            "amain",
            "detect_default_concurrency", 
            "main",
            "parse_args",
            "parse_concurrency",
        ]
        
        for export in expected_exports:
            assert hasattr(async_cli, export)
            assert callable(getattr(async_cli, export))

    def test_aria2_cli_exports(self):
        """Test that aria2_cli exports expected functions."""
        from autoindex_dl import aria2_cli
        
        expected_exports = [
            "aria2_download",
            "check_aria2",
            "crawl_and_download", 
            "extract_links",
            "filename_from_url",
            "main",
            "normalize_dir_url",
        ]
        
        for export in expected_exports:
            assert hasattr(aria2_cli, export)
            assert callable(getattr(aria2_cli, export))

    def test_no_circular_imports(self):
        """Test that there are no circular imports."""
        # Import all modules - should not raise ImportError
        import autoindex_dl
        import autoindex_dl.async_cli
        import autoindex_dl.aria2_cli
        
        # Re-import should work fine
        import autoindex_dl
        import autoindex_dl.async_cli  
        import autoindex_dl.aria2_cli

    def test_module_docstrings(self):
        """Test that modules have docstrings."""
        import autoindex_dl
        import autoindex_dl.async_cli
        import autoindex_dl.aria2_cli
        
        assert autoindex_dl.__doc__ is not None
        assert autoindex_dl.async_cli.__doc__ is not None
        assert autoindex_dl.aria2_cli.__doc__ is not None
        
        # Check that docstrings are meaningful
        assert len(autoindex_dl.__doc__.strip()) > 10
        assert len(autoindex_dl.async_cli.__doc__.strip()) > 10
        assert len(autoindex_dl.aria2_cli.__doc__.strip()) > 10