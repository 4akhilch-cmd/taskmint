import _taskmint_obs as _tm
import click

def test_command_context_class():

    class CustomContext(click.Context):
        pass

    class CustomCommand(click.Command):
        context_class = CustomContext
    command = CustomCommand('test')
    context = command.make_context('test', [])
    assert isinstance(context, CustomContext)
    _tm.obs(180000, ())

def test_context_invoke_type(runner):

    class CustomContext(click.Context):
        pass

    class CustomCommand(click.Command):
        context_class = CustomContext

    @click.command()
    @click.argument('first_id', type=int)
    @click.pass_context
    def second(ctx, first_id):
        assert isinstance(ctx, CustomContext)
        assert id(ctx) != first_id

    @click.command(cls=CustomCommand)
    @click.pass_context
    def first(ctx):
        assert isinstance(ctx, CustomContext)
        ctx.invoke(second, first_id=id(ctx))
    assert not runner.invoke(first).exception
    _tm.obs(180001, ())

def test_context_formatter_class():

    class CustomFormatter(click.HelpFormatter):

        def write_heading(self, heading):
            heading = click.style(heading, fg='yellow')
            return super().write_heading(heading)

    class CustomContext(click.Context):
        formatter_class = CustomFormatter
    context = CustomContext(click.Command('test', params=[click.Option(['--value'])]), color=True)
    _tm.obs(180002, (context.get_help(),))
    _tm.obs(180003, ())

def test_group_command_class(runner):

    class CustomCommand(click.Command):
        pass

    class CustomGroup(click.Group):
        command_class = CustomCommand
    group = CustomGroup()
    subcommand = group.command()(lambda: None)
    assert type(subcommand) is CustomCommand
    subcommand = group.command(cls=click.Command)(lambda: None)
    assert type(subcommand) is click.Command
    _tm.obs(180004, ())

def test_group_group_class(runner):

    class CustomSubGroup(click.Group):
        pass

    class CustomGroup(click.Group):
        group_class = CustomSubGroup
    group = CustomGroup()
    subgroup = group.group()(lambda: None)
    assert type(subgroup) is CustomSubGroup
    subgroup = group.command(cls=click.Group)(lambda: None)
    assert type(subgroup) is click.Group
    _tm.obs(180005, ())

def test_group_group_class_self(runner):

    class CustomGroup(click.Group):
        group_class = type
    group = CustomGroup()
    subgroup = group.group()(lambda: None)
    assert type(subgroup) is CustomGroup
    _tm.obs(180006, ())
